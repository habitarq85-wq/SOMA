#!/usr/bin/env python3
"""Agrega un proyecto nuevo al carrusel de la web publica de SOMA.

Hace todo el trabajo tedioso de una vez:
  1. Convierte la portada y las fotos del proyecto a WebP (quality 82).
  2. Guarda la portada en recursos_graficos/Carrusel_Caratula_proyectos/<Nombre>.webp
     y las fotos en recursos_graficos/Carrusel_por_proyecto/<Nombre>/*.webp
  3. Inserta el <div class="slide"> en web/Pagina Web 6.html (al inicio del
     carrusel, a la izquierda de Biblioteca FAUADY) y la entrada del proyecto
     en el diccionario projectAssets.
  4. Imprime el fragmento HTML por si prefieres pegarlo a mano.

Uso:
    python3 scripts_automatizacion/web/agregar_proyecto.py "Casa Beta"
    python3 scripts_automatizacion/web/agregar_proyecto.py "Casa Beta" \
        --portada "recursos_graficos/Carrusel_Caratula_proyectos/1.1 Casa Beta" \
        --fotos   "recursos_graficos/Carrusel_por_proyecto/Casa Beta"
    python3 scripts_automatizacion/web/agregar_proyecto.py "Casa Beta" --al-final
    python3 scripts_automatizacion/web/agregar_proyecto.py "Casa Beta" --sin-web

Es idempotente: si el proyecto ya esta en el HTML, no lo duplica.
"""

import argparse
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Falta Pillow. Instala con: pip install Pillow")

ROOT = Path(__file__).resolve().parents[2]
WEB_HTML = ROOT / "web" / "Pagina Web 6.html"
CARATULAS = ROOT / "recursos_graficos" / "Carrusel_Caratula_proyectos"
POR_PROYECTO = ROOT / "recursos_graficos" / "Carrusel_por_proyecto"

IMAGENES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
CLASES_SLIDE = {  # (razon ancho/alto) -> clase CSS del slide
    1.777: "p-16-9",
    1.5: "p-3-2",
    0.5625: "p-9-16",
}


def slug(nombre: str) -> str:
    """Normaliza el nombre para rutas y data-title (minusculas con guion)."""
    s = nombre.strip()
    s = re.sub(r"[áàä]", "a", s, flags=re.I)
    s = re.sub(r"[éèë]", "e", s, flags=re.I)
    s = re.sub(r"[íìï]", "i", s, flags=re.I)
    s = re.sub(r"[óòö]", "o", s, flags=re.I)
    s = re.sub(r"[úùü]", "u", s, flags=re.I)
    s = re.sub(r"[ñ]", "n", s, flags=re.I)
    s = re.sub(r"[^A-Za-z0-9\- ]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def a_webp(src: Path, dest: Path, calidad: int, forzar: bool) -> tuple:
    """Convierte src a WebP en dest. Devuelve (bytes_destino, ancho, alto, ratio)."""
    if dest.exists() and not forzar:
        with Image.open(dest) as im:
            w, h = im.size
        return dest.stat().st_size, w, h, w / h
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        im.save(dest, "WEBP", quality=calidad, method=6)
    return dest.stat().st_size, w, h, w / h


def detectar_portada(nombre: str, ruta: str | None) -> Path | None:
    if ruta:
        p = (ROOT / ruta).resolve() if not os.path.isabs(ruta) else Path(ruta)
        if p.is_dir():
            p = sorted(p.iterdir())[0]
        return p
    if not CARATULAS.exists():
        return None
    clave = slug(nombre).lower().replace(" ", "")
    cands = [
        f for f in CARATULAS.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGENES
        # excluye los WebP ya generados por este script
        and slug(f.stem).lower().replace(" ", "").replace("-", "") != clave
        and clave.replace("-", "") in slug(f.stem).lower().replace(" ", "").replace("-", "")
    ]
    if not cands:
        return None
    # prioriza los que empiezan con "1." (portadas numeradas)
    cands.sort(key=lambda f: (not re.match(r"^1[\s._-]", f.stem), f.stem))
    if len(cands) > 1:
        print(f"  ! Varias portadas candidatas, se usa: {cands[0].name}")
        for c in cands[1:]:
            print(f"      (descartada: {c.name})")
    return cands[0]


def detectar_fotos(nombre: str, ruta: str | None) -> Path | None:
    if ruta:
        p = (ROOT / ruta).resolve() if not os.path.isabs(ruta) else Path(ruta)
        return p if p.is_dir() else p.parent
    p = POR_PROYECTO / nombre
    return p if p.is_dir() else None


def clase_slide(ratio: float) -> str:
    """Devuelve la clase CSS del slide segun la proporcion de la portada."""
    clave = min(CLASES_SLIDE, key=lambda r: abs(r - ratio))
    if abs(clave - ratio) < 0.12:
        return CLASES_SLIDE[clave]
    return "p-16-9"


def slide_html(nombre: str, clase: str) -> str:
    return (
        f'                <div class="slide {clase}" onclick="openModal(this)" '
        f'data-title="{nombre}"><img loading="lazy" '
        f'src="../recursos_graficos/Carrusel_Caratula_proyectos/{nombre}.webp" '
        f'alt="{nombre}"><div class="slide-title">{nombre}</div></div>'
    )


def assets_html(nombre: str, fotos: list) -> str:
    lineas = [f'        "{nombre}": [',
              f'            "../recursos_graficos/Carrusel_Caratula_proyectos/{nombre}.webp",']
    for f in fotos:
        lineas.append(f'            "../recursos_graficos/Carrusel_por_proyecto/{nombre}/{f}",')
    lineas.append("        ],")
    return "\n".join(lineas)


def parchear_html(nombre: str, clase: str, fotos: list, al_final: bool) -> bool:
    if not WEB_HTML.exists():
        print(f"  ! No se encontro {WEB_HTML}")
        return False
    html = WEB_HTML.read_text(encoding="utf-8")

    if f'data-title="{nombre}"' in html:
        print(f"  = El proyecto '{nombre}' ya estaba en el HTML (no se duplica).")
        return False

    # 1) slide en el carrusel
    m = re.search(r'(<div class="slider" id="project-slider">\n)(.*?)(\n(\s*)</div>)',
                  html, re.S)
    if not m:
        print("  ! No se encontro #project-slider en el HTML")
        return False
    bloque = m.group(2)
    nuevo_slide = slide_html(nombre, clase)
    if al_final:
        nuevo_bloque = bloque + "\n" + nuevo_slide
    else:
        nuevo_bloque = nuevo_slide + "\n" + bloque
    html = html[:m.start(2)] + nuevo_bloque + html[m.end(2):]

    # 2) entrada en projectAssets
    m2 = re.search(r'(const projectAssets = \{\n)(.*?)(\n\s*\};)', html, re.S)
    if not m2:
        print("  ! No se encontro projectAssets en el HTML")
        return False
    bloque2 = m2.group(2)
    nueva = assets_html(nombre, fotos)
    html = html[:m2.start(2)] + nueva + "\n" + bloque2 + html[m2.end(2):]

    # backup antes de escribir
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = Path(tempfile.gettempdir()) / f"soma_web_backup_{stamp}.html"
    shutil.copy2(WEB_HTML, bak)
    WEB_HTML.write_text(html, encoding="utf-8")
    print(f"  + HTML actualizado (backup: {bak})")
    return True


def main():
    ap = argparse.ArgumentParser(description="Agrega un proyecto al carrusel de SOMA")
    ap.add_argument("nombre", help="Nombre del proyecto (como se vera en la web)")
    ap.add_argument("--portada", help="Ruta a la imagen de portada (o carpeta)")
    ap.add_argument("--fotos", help="Carpeta con las fotos del proyecto")
    ap.add_argument("--calidad", type=int, default=82, help="Calidad WebP (default 82)")
    ap.add_argument("--al-final", action="store_true", help="Insertar el slide al final")
    ap.add_argument("--sin-web", action="store_true", help="Solo generar imagenes, no tocar el HTML")
    ap.add_argument("--fuerza", action="store_true", help="Regenerar los WebP aunque ya existan")
    args = ap.parse_args()

    nombre = args.nombre.strip()
    print(f"\n=== SOMA | agregar proyecto '{nombre}' ===\n")

    # 1) portada
    print("1) Portada")
    src_portada = detectar_portada(nombre, args.portada)
    if not src_portada:
        print("  ! No se encontro la portada. Usa --portada 'ruta/imagen.png'")
        return 1
    print(f"  origen: {src_portada.relative_to(ROOT) if src_portada.is_relative_to(ROOT) else src_portada}")
    dest_portada = CARATULAS / f"{nombre}.webp"
    kb, w, h, ratio = a_webp(src_portada, dest_portada, args.calidad, args.fuerza)
    clase = clase_slide(ratio)
    print(f"  destino: {dest_portada.relative_to(ROOT)} ({kb/1024:.0f} KB, {w}x{h}, ratio {ratio:.2f} -> .{clase})")

    # 2) fotos
    print("2) Fotos del proyecto")
    fotos = []
    carpeta = detectar_fotos(nombre, args.fotos)
    if carpeta and carpeta.exists():
        # una foto por nombre: si existen PNG y WebP del mismo nombre, gana el original
        candidatos = [
            f for f in carpeta.iterdir()
            if f.is_file() and f.suffix.lower() in IMAGENES
            and f.resolve() != src_portada.resolve()
        ]
        por_stem = {}
        for f in candidatos:
            actual = por_stem.get(f.stem)
            if actual is None or (actual.suffix.lower() == ".webp" and f.suffix.lower() != ".webp"):
                por_stem[f.stem] = f
        for stem, f in sorted(por_stem.items(), key=lambda kv: kv[0].lower()):
            destino = POR_PROYECTO / nombre / f"{stem}.webp"
            kb2, w2, h2, r2 = a_webp(f, destino, args.calidad, args.fuerza)
            fotos.append(f"{stem}.webp")
            print(f"  + {f.name} -> {destino.relative_to(ROOT)} ({kb2/1024:.0f} KB, {w2}x{h2})")
    else:
        print("  (sin carpeta de fotos: el modal mostrara solo la portada)")

    # 3) HTML
    print("3) web/Pagina Web 6.html")
    if args.sin_web:
        print("  --sin-web: no se toca el HTML")
    else:
        parchear_html(nombre, clase, fotos, args.al_final)

    # 4) fragmento para pegar a mano
    print("\n--- Fragmento HTML (por si prefieres pegarlo a mano) ---")
    print(slide_html(nombre, clase))
    print()
    print(assets_html(nombre, fotos))

    print("\n--- Verificacion sugerida ---")
    print("  cd /tmp/opencode && node check_all.js    # orden, alcance, movil")
    print("  cd /tmp/opencode && node final2.js      # rueda, arrastre, clic")
    print(f"  Proyecto en el carrusel: {'al inicio' if not args.al_final else 'al final'}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
