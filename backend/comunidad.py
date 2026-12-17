"""
Comunidad SOMA — fotos efímeras de arquitectura (viven 96 h / 4 días).

- Pipeline de imágenes: valida el tipo real con Pillow, re-encodea a WebP
  (mata payloads maliciosos), borra EXIF/GPS, nombres UUID.
- Storage en disco local (recursos_graficos/comunidad) con capa abstraída
  para migrar a Supabase Storage al desplegar (Render usa disco efímero).
- Turnstile (Cloudflare) en endpoints de escritura; en desarrollo, si no hay
  secret configurado, se omite (dev_mode).
- Rate limits propios: 3 fotos/día, 10 comentarios/hora, 5 reports/día por IP.
- Moderación manual: el taller elimina fotos/comentarios desde /admin/comunidad.
- Purge diario: borra todo lo mayor a 96 h (DB + archivos).

Lección de red (AGENTS.md): desde Render solo HTTPS 443 — Turnstile y el
storage remoto se llaman por HTTPS, nunca por puertos alternativos.
"""
import datetime
import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from PIL import Image, ImageOps

from db import get_connection, execute, fetchone, fetchall, dictify

log = logging.getLogger("comunidad")

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROYECTO_DIR = os.path.dirname(BASE_DIR)
STORAGE_DIR = os.path.join(PROYECTO_DIR, "recursos_graficos", "comunidad")

# Storage remoto opcional (Supabase Storage por HTTPS). Si faltan las vars,
# se usa disco local. En Render el disco es efímero → conviene activarlo.
SB_URL = os.environ.get("SUPABASE_STORAGE_URL", "").strip().rstrip("/")
SB_KEY = (os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
          or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip())
SB_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "").strip() or "comunidad"

MAX_BYTES = 8 * 1024 * 1024       # 8 MB máx. de foto
MAX_BYTES_VIDEO = 15 * 1024 * 1024  # 15 MB máx. de clip de video
VIDEO_MAX_SEG = 10                # tope duro del cliente
VIDEO_TOLERANCIA_SEG = 1.5        # margen por el temporizador del navegador
VIDEO_MAX_LADO = 1920             # lado máx. del video (1080p)
MAX_PIXELES = 40_000_000          # tope anti "decompression bomb" (~40 MP)
Image.MAX_IMAGE_PIXELS = MAX_PIXELES
MAX_ANCHO = 1600                  # ancho máx. de la foto final
THUMB_ANCHO = 400                 # ancho del thumbnail
CALIDAD_FOTO = 80
CALIDAD_THUMB = 70
VIDA_HORAS = 96                   # 4 días
MAX_REPORTS_OCULTAR = 8

LIM_ALIAS = 30
LIM_CAPTION = 200
LIM_COMENTARIO = 500

# Alias reservados del taller (se normalizan: minúsculas, sin espacios/separadores).
ALIAS_RESERVADOS = {
    "soma", "somaarquitectura", "somataller", "somatallervirtual",
    "admin", "somaoficial", "oficial",
}

# Rate limits: (tipo) -> (max_usos, ventana_segundos)
RATE_LIMITS = {
    "foto": (3, 86400),        # 3 fotos por día por IP
    "comentario": (10, 3600),  # 10 comentarios por hora por IP
    "report": (5, 86400),      # 5 reports por día por IP
}

_turnstile_secret = os.environ.get("TURNSTILE_SECRET", "").strip()
_es_produccion = (
    os.environ.get("RENDER", "").lower() in ("1", "true", "yes")
    or os.environ.get("FLASK_ENV", "").lower() == "production"
    or os.environ.get("SOMA_ENV", "").lower() == "production"
)
_ip_salt = os.environ.get("COMMUNITY_SALT", "").strip() or "soma-salt-2026"

_rate_store = {}   # {clave: [timestamps]}
_rate_lock = threading.Lock()

os.makedirs(STORAGE_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Utilidades de texto / tiempo / IP
# ---------------------------------------------------------------------------
def ahora_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cutoff_iso(horas=VIDA_HORAS):
    t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=horas)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_ip(ip):
    """IP hasheada con sal — nunca se guarda la IP en claro (LFPDPPP MX)."""
    return hashlib.sha256((_ip_salt + (ip or "unknown")).encode()).hexdigest()[:24]


def limpiar_texto(s, max_len):
    s = (s or "").strip()
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)  # caracteres de control
    s = re.sub(r"\s+", " ", s)
    return s[:max_len]


def alias_valido(alias):
    return bool(re.fullmatch(r"[\w\s.\-]{2,30}", alias or "", re.UNICODE))


def _norm_alias(alias):
    return re.sub(r"[\s._\-]+", "", (alias or "").lower())


def alias_reservado(alias):
    """True si el alias pertenece al taller (oficial / protegido)."""
    return _norm_alias(alias) in ALIAS_RESERVADOS


# ---------------------------------------------------------------------------
# Rate limiting propio de la comunidad (ventanas independientes por tipo)
# Persistido en BD para ser real/compartido entre workers; fallback a memoria.
# ---------------------------------------------------------------------------
def _rate_check_mem(clave, ventana, max_n, ahora):
    with _rate_lock:
        win = [t for t in _rate_store.get(clave, []) if ahora - t < ventana]
        return len(win) < max_n


def _rate_commit_mem(clave, ventana, ahora):
    with _rate_lock:
        win = [t for t in _rate_store.get(clave, []) if ahora - t < ventana]
        win.append(ahora)
        _rate_store[clave] = win


def rate_check(ip, tipo):
    """True si aún cabe en el límite. NO consume cuota (para no castigar intentos fallidos)."""
    max_n, ventana = RATE_LIMITS[tipo]
    clave = f"{tipo}:{ip}"
    ahora = time.time()
    try:
        conn = get_connection()
        try:
            row = fetchone(conn,
                "SELECT COUNT(*) AS n FROM comunidad_rate WHERE clave=? AND ts > ?",
                (clave, ahora - ventana))
            return (row["n"] if row else 0) < max_n
        finally:
            conn.close()
    except Exception:
        return _rate_check_mem(clave, ventana, max_n, ahora)


def rate_commit(ip, tipo):
    """Consume 1 uso del límite. Llamar solo cuando la operación SÍ se completó."""
    max_n, ventana = RATE_LIMITS[tipo]
    clave = f"{tipo}:{ip}"
    ahora = time.time()
    try:
        conn = get_connection()
        try:
            execute(conn, "INSERT INTO comunidad_rate (clave, ts) VALUES (?, ?)", (clave, ahora))
            execute(conn, "DELETE FROM comunidad_rate WHERE clave=? AND ts <= ?",
                    (clave, ahora - ventana))
            conn.commit()
            return
        finally:
            conn.close()
    except Exception:
        _rate_commit_mem(clave, ventana, ahora)


def rate_ok(ip, tipo):
    """Chequea y consume en un solo paso (para endpoints baratos como reportar)."""
    if not rate_check(ip, tipo):
        return False
    rate_commit(ip, tipo)
    return True


# ---------------------------------------------------------------------------
# Storage — Supabase Storage (HTTPS REST, sin dependencias) con fallback a disco
# ---------------------------------------------------------------------------
def storage_remoto():
    return bool(SB_URL and SB_KEY)


def _sb_headers(content_type=None, upsert=False):
    h = {"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY}
    if content_type:
        h["Content-Type"] = content_type
    if upsert:
        h["x-upsert"] = "true"
    return h


def _sb_url(nombre=""):
    base = f"{SB_URL}/storage/v1/object/{SB_BUCKET}"
    if nombre:
        base += "/" + urllib.parse.quote(nombre, safe="")
    return base


def _sb_call(method, nombre="", data=None, content_type=None, upsert=False,
             url=None, json_body=None, timeout=20):
    target = url or _sb_url(nombre)
    body = data
    headers = _sb_headers(content_type, upsert)
    if json_body is not None:
        body = json.dumps(json_body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(target, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return 0, str(e).encode()


def _ruta(nombre):
    # nombres son UUID generados por nosotros — se valida además que no haya path traversal
    if "/" in nombre or "\\" in nombre or ".." in nombre:
        raise ValueError("nombre de archivo inválido")
    return os.path.join(STORAGE_DIR, nombre)


def _mime_por_nombre(nombre):
    ext = os.path.splitext(nombre or "")[1].lower()
    return {".mp4": "video/mp4", ".webm": "video/webm"}.get(ext, "image/webp")


def guardar_bytes(nombre, data, content_type="image/webp"):
    if storage_remoto():
        status, body = _sb_call("POST", nombre, data=data,
                                content_type=content_type, upsert=True, timeout=60)
        if status not in (200, 201):
            raise RuntimeError(
                f"Supabase Storage upload falló ({status}): {body[:200]!r}")
        return
    with open(_ruta(nombre), "wb") as f:
        f.write(data)


def borrar_archivo(nombre):
    if not nombre:
        return
    if storage_remoto():
        _sb_call("DELETE", nombre)
    try:
        os.remove(_ruta(nombre))
    except OSError:
        pass


def leer_archivo(nombre):
    """Bytes del archivo (disco primero, luego Supabase) o None."""
    try:
        ruta = _ruta(nombre)
    except ValueError:
        return None
    if os.path.exists(ruta):
        with open(ruta, "rb") as f:
            return f.read()
    if storage_remoto():
        status, body = _sb_call("GET", nombre)
        if status == 200:
            return body
    return None


def listar_archivos():
    nombres = set()
    try:
        for f in os.listdir(STORAGE_DIR):
            if os.path.isfile(os.path.join(STORAGE_DIR, f)):
                nombres.add(f)
    except OSError:
        pass
    if storage_remoto():
        offset = 0
        while True:
            status, body = _sb_call(
                "POST", url=f"{SB_URL}/storage/v1/object/list/{SB_BUCKET}",
                json_body={"prefix": "", "limit": 1000, "offset": offset})
            if status != 200:
                break
            try:
                items = json.loads(body.decode() or "[]")
            except Exception:
                break
            for it in items:
                nm = it.get("name")
                if nm:
                    nombres.add(nm)
            if len(items) < 1000:
                break
            offset += 1000
    return nombres


def migrar_local_a_remoto():
    """Sube los archivos locales de comunidad al storage remoto. Devuelve cuántos."""
    if not storage_remoto():
        return 0
    existentes = set()
    offset = 0
    while True:
        status, body = _sb_call(
            "POST", url=f"{SB_URL}/storage/v1/object/list/{SB_BUCKET}",
            json_body={"prefix": "", "limit": 1000, "offset": offset})
        if status != 200:
            break
        try:
            items = json.loads(body.decode() or "[]")
        except Exception:
            break
        existentes.update(it.get("name") for it in items if it.get("name"))
        if len(items) < 1000:
            break
        offset += 1000
    subidos = 0
    try:
        nombres = os.listdir(STORAGE_DIR)
    except OSError:
        nombres = []
    for f in nombres:
        p = os.path.join(STORAGE_DIR, f)
        if not os.path.isfile(p) or f in existentes:
            continue
        with open(p, "rb") as fh:
            data = fh.read()
        status, _ = _sb_call("POST", f, data=data,
                             content_type=_mime_por_nombre(f), upsert=True)
        if status in (200, 201):
            subidos += 1
    return subidos


# ---------------------------------------------------------------------------
# Filtro NSFW local (NudeNet + onnxruntime) — gratis, la imagen no sale del server
# ---------------------------------------------------------------------------
_NSFW_CLASES = {
    "FEMALE_GENITALIA_EXPOSED", "MALE_GENITALIA_EXPOSED",
    "FEMALE_BREAST_EXPOSED", "BUTTOCKS_EXPOSED", "ANUS_EXPOSED",
}
_NSFW_UMBRAL = 0.6
_nsfw = {"loaded": False, "detector": None, "lock": threading.Lock()}


def _nsfw_detector():
    if os.environ.get("NSFW_ENABLED", "1") != "1":
        return None
    if _nsfw["loaded"]:
        return _nsfw["detector"]
    with _nsfw["lock"]:
        if _nsfw["loaded"]:
            return _nsfw["detector"]
        try:
            from nudenet import NudeDetector
            _nsfw["detector"] = NudeDetector()
        except Exception as e:
            print(f"[COMUNIDAD] Filtro NSFW no disponible: {e}")
            _nsfw["detector"] = None
        _nsfw["loaded"] = True
    return _nsfw["detector"]


def _nsfw_check(img):
    """Lanza ValueError si detecta contenido sexual explícito. Falla abierto si no puede."""
    det = _nsfw_detector()
    if not det:
        return
    tmp = None
    try:
        img2 = img.copy()
        img2.thumbnail((1024, 1024), Image.LANCZOS)
        fd, tmp = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        img2.save(tmp, "PNG")
        for r in (det.detect(tmp) or []):
            if not isinstance(r, dict):
                continue
            cls = (r.get("class") or "").upper()
            score = float(r.get("score", 0) or 0)
            if score >= _NSFW_UMBRAL and cls in _NSFW_CLASES:
                raise ValueError("La imagen contiene contenido no permitido.")
    except ValueError:
        raise
    except Exception as e:
        print(f"[COMUNIDAD] NSFW no verificable ({e}) — se permite temporalmente")
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Pipeline de imagen — la seguridad real
# ---------------------------------------------------------------------------
def procesar_foto(file_storage):
    """Valida y re-encodea una subida.

    Devuelve (nombre_foto, nombre_thumb). Lanza ValueError con mensaje amable.
    """
    raw = file_storage.read()
    if not raw:
        raise ValueError("Archivo vacío.")
    if len(raw) > MAX_BYTES:
        raise ValueError("La imagen supera los 8 MB.")

    try:
        # verify() comprueba el formato real (magic bytes internos), no la extensión
        img = Image.open(io.BytesIO(raw))
        img.verify()
        img = Image.open(io.BytesIO(raw))  # verify() deja el handle inservible
        img.load()
        if img.width * img.height > MAX_PIXELES:
            raise ValueError("La imagen tiene demasiados píxeles.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("El archivo no es una imagen válida.")

    # GIF animado / SVG / etc.: aceptamos solo formatos raster sólidos
    if img.format not in ("JPEG", "PNG", "WEBP", "BMP", "TIFF", "GIF"):
        raise ValueError("Formato de imagen no permitido.")

    img = ImageOps.exif_transpose(img)  # respeta orientación vertical del teléfono
    img = img.convert("RGB")  # convierte y descarta metadatos heredados

    # Moderación de imagen (NudeNet local). Rechaza contenido sexual explícito.
    _nsfw_check(img)

    # Foto final
    foto = img.copy()
    foto.thumbnail((MAX_ANCHO, MAX_ANCHO), Image.LANCZOS)
    nombre_foto = uuid.uuid4().hex + ".webp"
    buf = io.BytesIO()
    foto.save(buf, "WEBP", quality=CALIDAD_FOTO, method=6)  # sin exif= → sin GPS
    guardar_bytes(nombre_foto, buf.getvalue())

    # Thumbnail
    thumb = img.copy()
    thumb.thumbnail((THUMB_ANCHO, THUMB_ANCHO), Image.LANCZOS)
    nombre_thumb = uuid.uuid4().hex + ".webp"
    buf2 = io.BytesIO()
    thumb.save(buf2, "WEBP", quality=CALIDAD_THUMB, method=6)
    guardar_bytes(nombre_thumb, buf2.getvalue())

    return nombre_foto, nombre_thumb


# ---------------------------------------------------------------------------
# Pipeline de video — clips cortos grabados en la web (máx. 10 s, sin audio)
# ---------------------------------------------------------------------------
_ffmpeg_cache = {"exe": None, "buscado": False}


def _ffmpeg_exe():
    if _ffmpeg_cache["buscado"]:
        return _ffmpeg_cache["exe"]
    exe = shutil.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception as e:
            print(f"[COMUNIDAD] ffmpeg no disponible: {e}")
            exe = None
    _ffmpeg_cache["exe"] = exe
    _ffmpeg_cache["buscado"] = True
    return exe


def _video_contenedor(raw):
    if len(raw) >= 12 and raw[4:8] == b"ftyp":
        return "mp4"
    if raw[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def _video_info(exe, path):
    """(duracion_s, tiene_video, ancho, alto) leyendo la salida de ffmpeg -i."""
    r = subprocess.run([exe, "-hide_banner", "-i", path],
                       capture_output=True, text=True, timeout=20)
    err = r.stderr or ""
    md = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    dur = None
    if md:
        dur = int(md.group(1)) * 3600 + int(md.group(2)) * 60 + float(md.group(3))
    tiene_video = "Video:" in err
    mm = re.search(r"Video:[^\n]*?[,\s](\d{2,5})x(\d{2,5})(?:[,\s]|$)", err)
    w, h = (int(mm.group(1)), int(mm.group(2))) if mm else (0, 0)
    return dur, tiene_video, w, h


def _ff_frame(exe, src, out, t):
    try:
        subprocess.run(
            [exe, "-y", "-hide_banner", "-loglevel", "error",
             "-ss", f"{max(0.0, t):.2f}", "-i", src, "-frames:v", "1",
             "-q:v", "3", out],
            capture_output=True, timeout=30)
    except Exception:
        pass
    return os.path.exists(out) and os.path.getsize(out) > 0


def procesar_video(file_storage):
    """Valida, quita audio (sin recomprimir) y genera poster.

    Devuelve (nombre_video, nombre_poster, duracion_s). Lanza ValueError amable.
    """
    raw = file_storage.read()
    if not raw:
        raise ValueError("Archivo vacío.")
    if len(raw) > MAX_BYTES_VIDEO:
        raise ValueError("El video supera los 15 MB.")
    cont = _video_contenedor(raw)
    if not cont:
        raise ValueError("Formato de video no permitido. Usa MP4 o WebM.")

    exe = _ffmpeg_exe()
    if not exe:
        raise RuntimeError("ffmpeg no disponible en el servidor")

    tmpdir = tempfile.mkdtemp(prefix="soma_vid_")
    try:
        src = os.path.join(tmpdir, "in." + cont)
        with open(src, "wb") as f:
            f.write(raw)

        try:
            dur, tiene_video, w, h = _video_info(exe, src)
        except Exception:
            raise ValueError("El archivo no es un video válido.")
        if not tiene_video or not dur or dur <= 0:
            raise ValueError("El archivo no es un video válido.")
        if dur > VIDEO_MAX_SEG + VIDEO_TOLERANCIA_SEG:
            raise ValueError(f"El video dura más de {VIDEO_MAX_SEG} segundos.")
        if dur < 0.3:
            raise ValueError("El video es demasiado corto.")
        if max(w, h) > VIDEO_MAX_LADO:
            raise ValueError("Resolución máxima: 1080p. Graba desde la cámara de la web.")

        # Reempaquetar: sin audio y con índice al inicio (streaming progresivo).
        out = os.path.join(tmpdir, "out." + cont)
        cmd = [exe, "-y", "-hide_banner", "-loglevel", "error", "-i", src,
               "-c:v", "copy", "-an"]
        if cont == "mp4":
            cmd += ["-movflags", "+faststart"]
        cmd.append(out)
        try:
            rr = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        except subprocess.TimeoutExpired:
            raise ValueError("No se pudo procesar el video (tiempo agotado).")
        if rr.returncode != 0 or not os.path.exists(out):
            log.warning("ffmpeg remux falló: %s", (rr.stderr or "")[-300:])
            raise ValueError("No se pudo procesar el video.")
        with open(out, "rb") as f:
            video_bytes = f.read()
        if len(video_bytes) > MAX_BYTES_VIDEO:
            raise ValueError("El video supera los 15 MB.")

        # Poster (primer fotograma útil)
        poster_jpg = os.path.join(tmpdir, "poster.jpg")
        t_poster = min(0.2, dur * 0.1)
        if not _ff_frame(exe, out, poster_jpg, t_poster):
            if not _ff_frame(exe, out, poster_jpg, 0):
                raise ValueError("No se pudo procesar el video.")
        try:
            img = Image.open(poster_jpg)
            img.load()
            img = img.convert("RGB")
        except Exception:
            raise ValueError("No se pudo procesar el video.")

        # Moderación NSFW por fotogramas (falla abierto si el detector no está)
        for frac in (0.15, 0.5, 0.85):
            fj = os.path.join(tmpdir, f"f_{int(frac * 100)}.jpg")
            if _ff_frame(exe, out, fj, dur * frac):
                try:
                    fi = Image.open(fj)
                    fi.load()
                    _nsfw_check(fi.convert("RGB"))
                    fi.close()
                except ValueError:
                    raise
                except Exception:
                    pass

        poster = img.copy()
        poster.thumbnail((800, 800), Image.LANCZOS)
        nombre_thumb = uuid.uuid4().hex + ".webp"
        buf = io.BytesIO()
        poster.save(buf, "WEBP", quality=72, method=6)
        guardar_bytes(nombre_thumb, buf.getvalue(), content_type="image/webp")

        ext = "mp4" if cont == "mp4" else "webm"
        mime = "video/mp4" if cont == "mp4" else "video/webm"
        nombre_video = uuid.uuid4().hex + "." + ext
        try:
            guardar_bytes(nombre_video, video_bytes, content_type=mime)
        except Exception:
            borrar_archivo(nombre_thumb)
            raise

        return nombre_video, nombre_thumb, round(float(dur), 2)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Reto propio (proof-of-work) — respaldo cuando Turnstile no carga (adblock/Brave)
# ---------------------------------------------------------------------------
POW_DIFICULTAD = 3          # ceros hexadecimales iniciales en SHA-256
POW_TTL_SEG = 300


def _pow_firma(nonce, expires, dificultad):
    msg = f"{nonce}:{expires}:{dificultad}".encode()
    return hmac.new(_ip_salt.encode(), msg, hashlib.sha256).hexdigest()[:32]


def crear_desafio_pow():
    nonce = secrets.token_hex(8)
    expires = int(time.time()) + POW_TTL_SEG
    return {
        "status": "success",
        "nonce": nonce,
        "expires": expires,
        "difficulty": POW_DIFICULTAD,
        "sig": _pow_firma(nonce, expires, POW_DIFICULTAD),
    }


def verificar_pow(token):
    try:
        pref, nonce, expires, dif, sig, counter = (token or "").split(".")
        if pref != "pow":
            return False, "pow invalido"
        expires_i, dif_i, c = int(expires), int(dif), int(counter)
    except Exception:
        return False, "pow invalido"
    if dif_i != POW_DIFICULTAD:
        return False, "pow invalido"
    ahora = int(time.time())
    if expires_i < ahora or expires_i > ahora + POW_TTL_SEG + 15:
        return False, "pow expirado"
    if not hmac.compare_digest(_pow_firma(nonce, expires_i, dif_i), sig):
        return False, "pow firma invalida"
    if c < 0 or c > 5_000_000:
        return False, "pow invalido"
    h = hashlib.sha256(f"{nonce}:{c}".encode()).hexdigest()
    if not h.startswith("0" * dif_i):
        return False, "pow sin resolver"
    return True, "pow"


def verificar_seguridad(token):
    token = (token or "").strip()
    if token.startswith("pow."):
        return verificar_pow(token)
    return verificar_turnstile(token)


# ---------------------------------------------------------------------------
# Cloudflare Turnstile (verificación server-side)
# ---------------------------------------------------------------------------
def verificar_turnstile(token):
    """Devuelve (ok, motivo). Fail-closed en producción si falta el secret."""
    if not _turnstile_secret:
        if _es_produccion:
            print("[COMUNIDAD] ERROR: TURNSTILE_SECRET no configurado en producción "
                  "— se rechazan las escrituras")
            return False, "captcha no configurado"
        return True, "dev"
    if not token:
        return False, "captcha faltante"
    try:
        data = urllib.parse.urlencode({
            "secret": _turnstile_secret,
            "response": token,
        }).encode()
        req = urllib.request.Request(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data=data,
            method="POST",
        )
        resp = urllib.request.urlopen(req, timeout=15)
        out = json.loads(resp.read().decode())
        exito = out.get("success", out.get("ok"))
        motivo = (out.get("error-codes") or ["captcha invalido"])[0]
        if not exito:
            print(f"[COMUNIDAD] Turnstile rechazado: {motivo}")
        return bool(exito), motivo
    except Exception as e:
        # Si Cloudflare no responde, no bloqueamos al usuario real:
        # el rate-limit + honeypot siguen activos. Se registra el fallo.
        print(f"[COMUNIDAD] Turnstile no verificable: {e}")
        return True, "skip"


# Aviso al taller cuando un contenido se oculta solo por acumular reportes.
_notificador = None


def set_notificador(fn):
    global _notificador
    _notificador = fn


def _avisar_oculto(tipo, rid, alias, reports):
    if not _notificador:
        return
    try:
        cuerpo = (
            f"La comunidad ocultó automáticamente {tipo} #{rid} al acumular "
            f"{reports} reportes.\nAlias: {alias or '—'}\n\n"
            "Revísalo o elimínalo en /admin/comunidad."
        )
        _notificador("habitarq85@gmail.com",
                     f"[SOMA Comunidad] {tipo} #{rid} oculto por reportes", cuerpo)
    except Exception as e:
        print(f"[COMUNIDAD] aviso de ocultamiento falló: {e}")


# ---------------------------------------------------------------------------
# Moderación manual — el taller elimina contenido desde /admin/comunidad
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Purge — todo lo mayor a VIDA_HORAS muere (DB + archivos)
# ---------------------------------------------------------------------------
def purge_comunidad():
    corte = cutoff_iso(VIDA_HORAS)
    conn = get_connection()
    borrar = []
    try:
        viejas = fetchall(conn,
            "SELECT id, filename, thumb FROM comunidad_fotos "
            "WHERE created_at < ? AND (fijado IS NULL OR fijado=0)", (corte,))
        viejas = [dictify(r) for r in viejas]
        ids = [v["id"] for v in viejas]
        borrar = [(v.get("filename"), v.get("thumb")) for v in viejas]

        if ids:
            ph = ",".join("?" * len(ids))
            execute(conn, f"DELETE FROM comunidad_comentarios WHERE foto_id IN ({ph})", ids)
            execute(conn, f"DELETE FROM comunidad_fotos WHERE id IN ({ph})", ids)
        # comentarios huérfanos por fecha (sin tocar los de fotos fijadas)
        execute(conn,
            "DELETE FROM comunidad_comentarios WHERE created_at < ? "
            "AND foto_id NOT IN (SELECT id FROM comunidad_fotos WHERE fijado=1)", (corte,))
        conn.commit()
    finally:
        conn.close()

    for fn, th in borrar:
        borrar_archivo(fn)
        borrar_archivo(th)

    # Limpieza de archivos huérfanos en disco (sin fila en DB)
    try:
        conn = get_connection()
        try:
            en_db = set()
            for col in ("filename", "thumb"):
                rows = fetchall(conn, f"SELECT {col} AS n FROM comunidad_fotos")
                en_db.update(r["n"] for r in rows if r["n"])
        finally:
            conn.close()
        for f in listar_archivos():
            if f not in en_db:
                borrar_archivo(f)
    except Exception as e:
        print(f"[COMUNIDAD] purge huérfanos: {e}")

    if borrar:
        print(f"[COMUNIDAD] Purge: {len(borrar)} fotos (> {VIDA_HORAS} h) eliminadas")
    return len(borrar)


def bucle_periodico(fn, intervalo_seg, etiqueta):
    """Hilo daemon: ejecuta fn() al inicio y luego cada intervalo."""
    def _loop():
        while True:
            try:
                fn()
            except Exception as e:
                print(f"[COMUNIDAD] Error en {etiqueta}: {e}")
            time.sleep(intervalo_seg)
    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    return t


def iniciar_jobs():
    """Arranca el hilo de purge (cada 6 h). La moderación es manual."""
    bucle_periodico(purge_comunidad, 6 * 3600, "purge")
    print("[COMUNIDAD] Jobs iniciados: purge cada 6 h")


_ADMIN_HTML = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SOMA · Moderar comunidad</title>
<style>
:root{--accent:#d45e2c}
*{box-sizing:border-box}
body{margin:0;background:#0a0a0a;color:#f4f1ee;font-family:Georgia,serif}
header{padding:16px 22px;border-bottom:1px solid rgba(255,255,255,.1);display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-family:'JetBrains Mono',monospace;font-size:.78rem;letter-spacing:.18em;text-transform:uppercase;color:var(--accent);margin:0}
main{padding:22px;max-width:1100px;margin:0 auto}
h2{font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.18em;text-transform:uppercase;color:rgba(244,241,238,.5);margin:26px 0 12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.card{border:1px solid rgba(255,255,255,.12);border-radius:8px;overflow:hidden;background:#111;display:flex;flex-direction:column}
.card img,.card video{width:100%;aspect-ratio:4/3;object-fit:cover;background:#000}
.card .b{padding:10px 12px;display:flex;flex-direction:column;gap:6px}
.meta{font-family:'JetBrains Mono',monospace;font-size:.54rem;letter-spacing:.06em;color:rgba(244,241,238,.55);text-transform:uppercase}
.cap{font-size:.85rem;line-height:1.4;margin:0}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:4px}
.tag{font-family:'JetBrains Mono',monospace;font-size:.5rem;letter-spacing:.08em;text-transform:uppercase;padding:2px 7px;border-radius:99px;border:1px solid rgba(255,255,255,.2);color:rgba(244,241,238,.7)}
.tag.warn{border-color:#c0392b;color:#ff8a7a}
.tag.pin{border-color:var(--accent);color:var(--accent)}
.del{font-family:'JetBrains Mono',monospace;font-size:.54rem;letter-spacing:.1em;text-transform:uppercase;background:none;border:1px solid rgba(255,80,60,.5);color:#ff7b6b;padding:6px 10px;border-radius:4px;cursor:pointer}
.del:hover{background:rgba(255,80,60,.12)}
.com{border:1px solid rgba(255,255,255,.1);border-radius:6px;padding:10px 12px;margin-bottom:8px;background:#0d0d0d}
.com p{margin:4px 0 0;font-size:.85rem;line-height:1.45;white-space:pre-wrap;word-break:break-word}
.empty{font-family:'JetBrains Mono',monospace;font-size:.6rem;color:rgba(244,241,238,.4);padding:14px 0}
a{color:var(--accent)}
</style></head>
<body>
<header><h1>Moderar · Red efímera</h1><span class="meta"><a href="/">← Volver a la web</a></span></header>
<main>
<div id="msg" class="meta"></div>
<h2>Fotos <span id="nf"></span></h2>
<div class="grid" id="fotos"></div>
<h2>Comentarios <span id="nc"></span></h2>
<div id="comentarios"></div>
</main>
<script>
function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;}
function fecha(iso){try{var d=new Date(iso);return isNaN(d)?'':d.toLocaleString('es-MX');}catch(e){return '';}}
async function cargar(){
  var msg=document.getElementById('msg');msg.textContent='Cargando…';
  try{
    var r=await fetch('/admin/comunidad/datos',{credentials:'same-origin'});
    if(!r.ok)throw new Error('HTTP '+r.status);
    var d=await r.json();
    renderFotos(d.fotos||[]);renderCom(d.comentarios||[]);msg.textContent='';
  }catch(e){msg.textContent='Error al cargar: '+e.message;}
}
function renderFotos(lista){
  var wrap=document.getElementById('fotos');wrap.textContent='';
  document.getElementById('nf').textContent='('+lista.length+')';
  if(!lista.length){wrap.appendChild(el('div','empty','Sin fotos.'));return;}
  lista.forEach(function(f){
    var c=el('div','card');
    if(f.tipo==='video'&&f.video_url){var vd=document.createElement('video');vd.src=f.video_url;vd.poster=f.thumb_url||'';vd.controls=true;vd.muted=true;vd.playsInline=true;vd.preload='metadata';c.appendChild(vd);}
    else if(f.thumb_url){var im=document.createElement('img');im.src=f.thumb_url;im.loading='lazy';im.alt='';c.appendChild(im);}
    var b=el('div','b');
    b.appendChild(el('div','meta','#'+f.id+' · '+f.alias+' · '+fecha(f.created_at)+(f.tipo==='video'?' · VIDEO':'')));
    b.appendChild(el('p','cap',f.caption||''));
    var row=el('div','row');
    if(f.fijado)row.appendChild(el('span','tag pin','Fijada'));
    if(f.oculto)row.appendChild(el('span','tag warn','Oculta'));
    if(f.reports>0)row.appendChild(el('span','tag','Reportes '+f.reports));
    var btn=el('button','del','Eliminar');
    btn.addEventListener('click',function(){borrar('foto',f.id);});
    row.appendChild(btn);b.appendChild(row);c.appendChild(b);wrap.appendChild(c);
  });
}
function renderCom(lista){
  var wrap=document.getElementById('comentarios');wrap.textContent='';
  document.getElementById('nc').textContent='('+lista.length+')';
  if(!lista.length){wrap.appendChild(el('div','empty','Sin comentarios.'));return;}
  lista.forEach(function(c){
    var d=el('div','com');
    d.appendChild(el('div','meta','#'+c.id+' · foto #'+c.foto_id+' · '+c.alias+' · '+fecha(c.created_at)));
    d.appendChild(el('p',null,c.texto||''));
    var row=el('div','row');
    if(c.oculto)row.appendChild(el('span','tag warn','Oculto'));
    if(c.reports>0)row.appendChild(el('span','tag','Reportes '+c.reports));
    var btn=el('button','del','Eliminar');
    btn.addEventListener('click',function(){borrar('comentario',c.id);});
    row.appendChild(btn);d.appendChild(row);wrap.appendChild(d);
  });
}
async function borrar(tipo,id){
  if(!confirm('¿Eliminar '+tipo+' #'+id+'? Esta acción no se puede deshacer.'))return;
  try{
    var r=await fetch('/admin/comunidad/eliminar',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({tipo:tipo,id:id})});
    if(!r.ok)throw new Error('HTTP '+r.status);
    await cargar();
  }catch(e){alert('No se pudo eliminar: '+e.message);}
}
cargar();
</script>
</body></html>"""


# ---------------------------------------------------------------------------
# Rutas Flask
# ---------------------------------------------------------------------------
def register(app):
    from flask import request, jsonify, send_from_directory

    def _ip():
        # IP real del cliente: Cloudflare (CF-Connecting-IP) → X-Forwarded-For → proxy.
        cf = request.headers.get("CF-Connecting-IP", "").strip()
        if cf:
            return cf
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            primero = [p.strip() for p in xff.split(",") if p.strip()]
            if primero:
                return primero[0]
        return request.remote_addr or "unknown"

    def _err(msg, code=400):
        return jsonify({"status": "error", "message": msg}), code

    # Config pública para el frontend (sitekey Turnstile + modo dev)
    @app.route("/api/comunidad/config")
    def com_config():
        sitekey = os.environ.get("TURNSTILE_SITE_KEY", "").strip()
        return jsonify({
            "status": "success",
            "turnstile_site_key": sitekey,
            "dev_mode": (not _turnstile_secret) and not _es_produccion,
            "vida_horas": VIDA_HORAS,
        })

    @app.route("/api/comunidad/challenge")
    def com_challenge():
        return jsonify(crear_desafio_pow())

    @app.route("/api/comunidad/diag", methods=["POST"])
    def com_diag():
        data = request.get_json(silent=True) or request.form
        def cut(k, n=500):
            return str(data.get(k, ""))[:n]
        try:
            tam = data.get("tamano")
            try:
                tam = int(tam)
            except (TypeError, ValueError):
                tam = 0
            elapsed = data.get("elapsed_ms")
            try:
                elapsed = int(elapsed)
            except (TypeError, ValueError):
                elapsed = 0
            online = data.get("online")
            online = None if online is None else bool(online)
            conn = get_connection()
            try:
                execute(conn,
                    "INSERT INTO comunidad_diag "
                    "(created_at, stage, message, detail, archivo, tamano, mime, elapsed_ms, ua, online, extra) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (ahora_iso(), cut("stage", 40), cut("message"), cut("detail", 1000),
                     cut("archivo", 200), tam, cut("mime", 100), elapsed,
                     cut("ua", 400), online, cut("extra", 1000)))
                conn.commit()
            finally:
                conn.close()
        except Exception:
            log.exception("com_diag: no se pudo registrar")
        return jsonify({"status": "success"})

    # ---- Feed paginado (solo vivos: últimos 96 h, no ocultos) ----
    @app.route("/api/comunidad/fotos")
    def com_fotos():
        try:
            cursor = request.args.get("cursor", type=int) or 0
            limit = min(request.args.get("limit", type=int) or 12, 24)
            conn = get_connection()
            try:
                if cursor:
                    rows = fetchall(conn,
                        "SELECT id, alias, caption, filename, thumb, created_at, fijado, tipo, duracion "
                        "FROM comunidad_fotos WHERE oculto=0 AND (fijado IS NULL OR fijado=0) "
                        "AND created_at >= ? AND id < ? "
                        "ORDER BY id DESC LIMIT ?", (cutoff_iso(), cursor, limit))
                else:
                    rows = fetchall(conn,
                        "SELECT id, alias, caption, filename, thumb, created_at, fijado, tipo, duracion "
                        "FROM comunidad_fotos WHERE oculto=0 AND (fijado=1 OR created_at >= ?) "
                        "ORDER BY fijado DESC, id DESC LIMIT ?", (cutoff_iso(), limit))
                out = []
                for r in rows:
                    r = dictify(r)
                    n = fetchone(conn,
                        "SELECT COUNT(*) AS n FROM comunidad_comentarios "
                        "WHERE foto_id=? AND oculto=0", (r["id"],))
                    out.append({
                        "id": r["id"],
                        "alias": r["alias"],
                        "caption": r["caption"],
                        "thumb": f"/recursos_graficos/comunidad/{r['thumb']}",
                        "foto": f"/recursos_graficos/comunidad/{r['filename']}",
                        "created_at": r["created_at"],
                        "n_comentarios": n["n"] if n else 0,
                        "oficial": alias_reservado(r["alias"]),
                        "fijado": bool(r["fijado"]),
                        "tipo": r.get("tipo") or "foto",
                        "duracion": r.get("duracion"),
                    })
                next_cursor = out[-1]["id"] if len(out) == limit else None
                return jsonify({"status": "success", "fotos": out, "next_cursor": next_cursor})
            finally:
                conn.close()
        except Exception as e:
            return _err(str(e), 500)

    # ---- Comentarios de una foto ----
    @app.route("/api/comunidad/fotos/<int:foto_id>/comentarios")
    def com_comentarios(foto_id):
        conn = get_connection()
        try:
            foto = fetchone(conn,
                "SELECT id FROM comunidad_fotos WHERE id=? AND oculto=0 AND created_at >= ?",
                (foto_id, cutoff_iso()))
            if not foto:
                return _err("Foto no encontrada o expirada", 404)
            rows = fetchall(conn,
                "SELECT id, alias, texto, created_at FROM comunidad_comentarios "
                "WHERE foto_id=? AND oculto=0 ORDER BY id ASC", (foto_id,))
            return jsonify({"status": "success",
                            "comentarios": [dictify(r) for r in rows]})
        finally:
            conn.close()

    @app.route("/api/comunidad/fotos/<int:foto_id>/comentarios", methods=["POST"])
    def com_nuevo_comentario(foto_id):
        data = request.get_json(silent=True) or {}
        if data.get("_h"):
            return _err("bot", 403)
        ip = _ip()
        if not rate_check(ip, "comentario"):
            return _err("rate_limit", 429)
        ok, motivo = verificar_seguridad(data.get("turnstile_token"))
        if not ok:
            return _err(f"captcha: {motivo}", 403)

        alias = limpiar_texto(data.get("alias", ""), LIM_ALIAS)
        texto = limpiar_texto(data.get("texto", ""), LIM_COMENTARIO)
        if not alias_valido(alias):
            return _err("Alias inválido (2-30 caracteres)")
        if alias_reservado(alias):
            return _err("Ese nickname está reservado")
        if len(texto) < 2:
            return _err("El comentario está vacío")

        conn = get_connection()
        try:
            foto = fetchone(conn,
                "SELECT id FROM comunidad_fotos WHERE id=? AND oculto=0 AND created_at >= ?",
                (foto_id, cutoff_iso()))
            if not foto:
                return _err("Foto no encontrada o expirada", 404)
            execute(conn,
                "INSERT INTO comunidad_comentarios (foto_id, texto, alias, ip_hash, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (foto_id, texto, alias, hash_ip(ip), ahora_iso()))
            conn.commit()
            rate_commit(ip, "comentario")
            return jsonify({"status": "success"})
        finally:
            conn.close()

    # ---- Subida de foto ----
    @app.route("/api/comunidad/fotos", methods=["POST"])
    def com_subir():
        if request.form.get("_h"):
            return _err("bot", 403)
        if request.form.get("consent") != "1":
            return _err("Debes aceptar el aviso de privacidad y los términos de subida")
        ip = _ip()
        if not rate_check(ip, "foto"):
            return _err("Límite diario de publicaciones alcanzado (3 por día)", 429)
        ok, motivo = verificar_seguridad(request.form.get("turnstile_token"))
        if not ok:
            return _err(f"captcha: {motivo}", 403)

        alias = limpiar_texto(request.form.get("alias", ""), LIM_ALIAS)
        caption = limpiar_texto(request.form.get("caption", ""), LIM_CAPTION)
        if not alias_valido(alias):
            return _err("Alias inválido (2-30 caracteres)")
        if alias_reservado(alias):
            return _err("Ese nickname está reservado")
        if len(caption) < 3:
            return _err("Escribe un pie de foto de al menos 3 caracteres")

        file = request.files.get("foto")
        if not file or not file.filename:
            return _err("Falta la imagen o el video")
        try:
            cabeza = file.stream.read(12)
            file.stream.seek(0)
        except Exception:
            cabeza = b""
        es_video = (_video_contenedor(cabeza) is not None
                    or (file.mimetype or "").lower().startswith("video/"))
        tipo = "video"
        duracion = None
        try:
            if es_video:
                nombre_foto, nombre_thumb, duracion = procesar_video(file)
            else:
                tipo = "foto"
                nombre_foto, nombre_thumb = procesar_foto(file)
        except ValueError as e:
            return _err(str(e))
        except Exception:
            log.exception("com_subir: error al procesar archivo")
            return _err("No se pudo procesar el video" if es_video else "No se pudo procesar la imagen", 500)

        conn = get_connection()
        try:
            execute(conn,
                "INSERT INTO comunidad_fotos "
                "(filename, thumb, caption, alias, ip_hash, created_at, tipo, duracion) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (nombre_foto, nombre_thumb, caption, alias, hash_ip(ip), ahora_iso(), tipo, duracion))
            conn.commit()
            rate_commit(ip, "foto")
        except Exception:
            borrar_archivo(nombre_foto)
            borrar_archivo(nombre_thumb)
            log.exception("com_subir: fallo al guardar publicación")
            return _err("No se pudo guardar la publicación. Reintenta.", 500)
        finally:
            conn.close()

        return jsonify({
            "status": "success",
            "tipo": tipo,
            "duracion": duracion,
            "thumb": f"/recursos_graficos/comunidad/{nombre_thumb}",
            "foto": f"/recursos_graficos/comunidad/{nombre_foto}",
        })

    # ---- Reportar (foto o comentario) → a N reports se oculta solo ----
    @app.route("/api/comunidad/reportar", methods=["POST"])
    def com_reportar():
        data = request.get_json(silent=True) or {}
        ip = _ip()
        if not rate_ok(ip, "report"):
            return _err("rate_limit", 429)
        tipo = data.get("tipo")
        try:
            rid = int(data.get("id"))
        except (TypeError, ValueError):
            return _err("Parámetros inválidos")
        if tipo not in ("foto", "comentario"):
            return _err("Parámetros inválidos")
        tabla = "comunidad_fotos" if tipo == "foto" else "comunidad_comentarios"
        ip_hash = hash_ip(ip)
        conn = get_connection()
        try:
            row = fetchone(conn, f"SELECT reports, oculto, alias FROM {tabla} WHERE id=?", (rid,))
            if not row:
                return _err("No encontrado", 404)
            # Un reporte por IP por publicación (no duplicar).
            ya = fetchone(conn,
                "SELECT id FROM comunidad_reportes WHERE tipo=? AND ref_id=? AND ip_hash=?",
                (tipo, rid, ip_hash))
            ocultado = False
            alias = row["alias"]
            if not ya:
                try:
                    execute(conn,
                        "INSERT INTO comunidad_reportes (tipo, ref_id, ip_hash, created_at) "
                        "VALUES (?, ?, ?, ?)", (tipo, rid, ip_hash, ahora_iso()))
                except Exception:
                    # Carrera: otra petición ya lo insertó → tratar como duplicado.
                    conn.rollback()
                    return jsonify({"status": "success"})
                execute(conn, f"UPDATE {tabla} SET reports = reports + 1 WHERE id=?", (rid,))
                row = fetchone(conn, f"SELECT reports, oculto, alias FROM {tabla} WHERE id=?", (rid,))
                if row and row["reports"] >= MAX_REPORTS_OCULTAR and not row["oculto"]:
                    execute(conn, f"UPDATE {tabla} SET oculto=1 WHERE id=?", (rid,))
                    ocultado = True
                    alias = row["alias"]
            conn.commit()
            if ocultado:
                threading.Thread(target=_avisar_oculto,
                                 args=(tipo, rid, alias, MAX_REPORTS_OCULTAR),
                                 daemon=True).start()
            # respuesta neutra: no revelar el umbral ni el estado
            return jsonify({"status": "success"})
        finally:
            conn.close()

    # ---- Panel de moderación (protegido por Basic Auth) ----
    @app.route("/admin/comunidad", methods=["GET"])
    def com_admin_panel():
        return _ADMIN_HTML, 200, {"Content-Type": "text/html; charset=utf-8"}

    @app.route("/admin/comunidad/datos", methods=["GET"])
    def com_admin_datos():
        conn = get_connection()
        try:
            fotos = [dictify(r) for r in fetchall(conn,
                "SELECT id, alias, caption, created_at, fijado, oculto, reports, thumb, filename, tipo, duracion "
                "FROM comunidad_fotos ORDER BY id DESC")]
            comentarios = [dictify(r) for r in fetchall(conn,
                "SELECT id, foto_id, alias, texto, created_at, oculto, reports "
                "FROM comunidad_comentarios ORDER BY id DESC")]
        finally:
            conn.close()
        for f in fotos:
            f["thumb_url"] = f"/recursos_graficos/comunidad/{f['thumb']}"
            f["video_url"] = f"/recursos_graficos/comunidad/{f['filename']}" if f.get("tipo") == "video" else None
            f["tipo"] = f.get("tipo") or "foto"
            f["fijado"] = bool(f.get("fijado"))
            f["oculto"] = bool(f.get("oculto"))
        for c in comentarios:
            c["oculto"] = bool(c.get("oculto"))
        return jsonify({"fotos": fotos, "comentarios": comentarios})

    # ---- Jobs manuales (protegidos por Basic Auth del dashboard) ----
    @app.route("/admin/comunidad/purge", methods=["POST"])
    def com_admin_purge():
        n = purge_comunidad()
        return jsonify({"status": "success", "borradas": n})

    @app.route("/admin/comunidad/eliminar", methods=["POST"])
    def com_admin_eliminar():
        data = request.get_json(silent=True) or request.form
        tipo = data.get("tipo")
        try:
            rid = int(data.get("id"))
        except (TypeError, ValueError):
            return _err("Parámetros inválidos")
        conn = get_connection()
        try:
            if tipo == "foto":
                row = fetchone(conn,
                    "SELECT filename, thumb FROM comunidad_fotos WHERE id=?", (rid,))
                if not row:
                    return _err("No encontrado", 404)
                row = dictify(row)
                execute(conn,
                    "DELETE FROM comunidad_reportes WHERE tipo='comentario' AND ref_id IN "
                    "(SELECT id FROM comunidad_comentarios WHERE foto_id=?)", (rid,))
                execute(conn, "DELETE FROM comunidad_comentarios WHERE foto_id=?", (rid,))
                execute(conn, "DELETE FROM comunidad_reportes WHERE tipo='foto' AND ref_id=?", (rid,))
                execute(conn, "DELETE FROM comunidad_fotos WHERE id=?", (rid,))
                conn.commit()
            elif tipo == "comentario":
                row = fetchone(conn,
                    "SELECT id FROM comunidad_comentarios WHERE id=?", (rid,))
                if not row:
                    return _err("No encontrado", 404)
                execute(conn, "DELETE FROM comunidad_reportes WHERE tipo='comentario' AND ref_id=?", (rid,))
                execute(conn, "DELETE FROM comunidad_comentarios WHERE id=?", (rid,))
                conn.commit()
            else:
                return _err("Tipo inválido")
        finally:
            conn.close()
        if tipo == "foto":
            borrar_archivo(row.get("filename"))
            borrar_archivo(row.get("thumb"))
        return jsonify({"status": "success", "eliminado": tipo, "id": rid})

    @app.route("/admin/comunidad/migrar-storage", methods=["POST"])
    def com_admin_migrar():
        return jsonify({"status": "success",
                        "remoto": storage_remoto(),
                        "subidos": migrar_local_a_remoto()})
