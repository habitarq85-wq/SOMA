# Contexto de Sesión — Algoritmo SOMA

## 🍳 RECETA RÁPIDA — Agregar un proyecto nuevo al carrusel de la web

> Lee esto primero si te piden meter un proyecto nuevo (Casa Beta, Hotel X, etc.).

### Método automático (1 comando) — recomendado
```bash
cd "/home/juan/Documentos/PROYECTO SOMA"
python3 scripts_automatizacion/web/agregar_proyecto.py "Casa Beta"
```
El script (`scripts_automatizacion/web/agregar_proyecto.py`) hace TODO:
1. Detecta la portada en `recursos_graficos/Carrusel_Caratula_proyectos/` (busca un archivo con el nombre del proyecto; prioriza los que empiezan con `1.`).
2. Detecta las fotos en `recursos_graficos/Carrusel_por_proyecto/<Nombre>/`.
3. Convierte todo a **WebP** (quality 82) → portada en `Carrusel_Caratula_proyectos/<Nombre>.webp`, fotos en `Carrusel_por_proyecto/<Nombre>/<foto>.webp`.
4. Elige la clase CSS del slide según la proporción de la portada: 16:9 → `p-16-9`, 3:2 → `p-3-2`, 9:16 → `p-9-16`.
5. Inserta el `<div class="slide">` **al inicio** de `#project-slider` (a la izquierda de Biblioteca FAUADY) y la entrada del proyecto en `projectAssets` (con la coma final incluida — si falta, se rompe el JS).
6. Deja un **backup** del HTML en `/tmp/soma_web_backup_<fecha>.html` e imprime el fragmento para pegar a mano.

Opciones útiles: `--portada "ruta"` · `--fotos "ruta"` · `--al-final` · `--sin-web` · `--fuerza` (regenera los WebP).

### Método manual (si prefieres pegar tú)
1. **Convertir a WebP** (PIL, `quality=82, method=6` → ~90 % menos peso):
   ```python
   from PIL import Image
   Image.open(src).convert("RGB").save(dest, "WEBP", quality=82, method=6)
   ```
2. **Portada** → `recursos_graficos/Carrusel_Caratula_proyectos/<Nombre>.webp`.
3. **Fotos** → `recursos_graficos/Carrusel_por_proyecto/<Nombre>/<Foto>.webp`.
4. **Slide** dentro de `<div class="slider" id="project-slider">`:
   ```html
   <div class="slide p-16-9" onclick="openModal(this)" data-title="<Nombre>"><img loading="lazy" src="../recursos_graficos/Carrusel_Caratula_proyectos/<Nombre>.webp" alt="<Nombre>"><div class="slide-title"><Nombre></div></div>
   ```
5. **Entrada** en `const projectAssets = { ... }` (la portada va primero, luego las fotos; **termina la entrada con `],`**):
   ```js
   "<Nombre>": [
       "../recursos_graficos/Carrusel_Caratula_proyectos/<Nombre>.webp",
       "../recursos_graficos/Carrusel_por_proyecto/<Nombre>/<Foto>.webp"
   ],
   ```

### Reglas y trampas (importantes)
- **`data-title` debe ser idéntico a la clave de `projectAssets`** (incluidas tildes y mayúsculas). Si no coinciden, el modal abre **sin imágenes**.
- La proporción de las miniaturas del modal la calcula el JS solo (`t-16-9` / `t-3-2` / `t-9-16` según el ratio real de cada imagen) → no hay que declarar nada.
- Las imágenes del carrusel usan `loading="lazy"`: solo cargan cuando el slide entra al viewport. Para probarlas, hay que desplazar el strip hasta el final (`sl.scrollLeft = sl.scrollWidth`).
- Las portadas pueden venir **sin extensión** (`1.1 Casa Alpha`): renómbralas a `.png` para que el navegador las sirva bien.
- En desktop el carrusel **no tiene barra de scroll**: se recorre con el efecto de proximidad (mueve el mouse a los bordes) o **arrastrando con el mouse**. La rueda vertical sigue bajando la página.
- No tocar el bloque `@media (hover: none)` (táctil): usa `overflow-x: auto` + `scroll-snap-type: x mandatory` a propósito.
- No uses `setPointerCapture()` en `pointerdown`: rompe el clic del slide (el `click` se dispara en el slider y el modal no abre). La captura va **por umbral** (> 6 px).

### Verificación obligatoria (Puppeteer)
```bash
cd /tmp/opencode
node check_all.js   # orden de slides, alcance del efecto de proximidad, modal de Casa Alpha, 4 viewports de móvil
node final2.js     # rueda vertical (no debe atraparse), arrastre, clic limpio (modal abre), arrastre+clic (no abre)
node resp_alpha.js # medidas de cada slide por viewport (cabe todo en landscape, sin overflow horizontal)
```
Antes de dar por buena la sesión, revisa que no haya errores de JS ni respuestas ≥ 400 (el **401 de `/favicon.ico`** es preexistente y no cuenta).

---

## Sesión: 15 Dic 2026 ✅ — Comunidad en producción (Render + Supabase Storage + Turnstile)

- **Producción activa**: `https://soma-arquitectura.com` y `https://soma-853c.onrender.com`; commits `b3ea658` → `b2a18b1`.
- **Render env**: `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET`, `SUPABASE_STORAGE_URL`, `SUPABASE_STORAGE_BUCKET=comunidad`, `SUPABASE_SERVICE_KEY`, `COMMUNITY_SALT`. Storage verificado (foto/thumb HTTP 200 `image/webp`).
- **Turnstile**:
  - Widget en modo **Managed** (Invisible no mostraba nada y no emitía token).
  - Contenedor visible 300×65 con `appearance:"interaction-only"`, `pointer-events` solo durante reto; callbacks de error/timeout con código visible en consola/mensaje (`cb2bb80`, `1d9c611`).
  - **Fix crítico** (`3e15ab0`): `verificar_turnstile` leía `out.get("ok")`; Cloudflare devuelve **`success`**. Todos los tokens válidos se rechazaban con `captcha: captcha invalido`.
  - **Rendimiento** (`b2a18b1`): token cacheado 240 s + precarga del siguiente tras cada envío.
  - **Brave**: Shields bloquea `challenges.cloudflare.com` → “No se pudo verificar el navegador”; desactivar Shields para el dominio. La imagen “no encontrada” en PC era caché del navegador (servidor 200 en ambos dominios).
- **Lección**: Siteverify usa `success`, no `ok`; si no hay `error-codes`, el mensaje genérico oculta el fallo real.
- **Pendiente**: rotar contraseña de BD en claro en `render.yaml` (opcional).

---

## Sesión: 14 Dic 2026 ✅ — Endurecimiento de Comunidad (críticos + legales + quick wins)

Se resolvió el análisis crítico con soluciones **gratuitas**:
- **Turnstile real** (widget invisible único, token fresco por envío); sigue `dev_mode` en local sin sitekey.
- **ProxyFix** + `_ip()` con `CF-Connecting-IP`/`X-Forwarded-For`.
- **Rate limits en BD** (`comunidad_rate`) con fallback a memoria.
- **NSFW local** con `nudenet 3.4.2` (`_nsfw_check`, umbral 0.6).
- **Reportes con dedup** (`comunidad_reportes` único por IP/publicación) + umbral 8.
- **Alias reservados** + insignia **Oficial**.
- **Legal**: modal aviso/términos + checkbox de consentimiento obligatorio (`consent=1` backend).
- **Quick wins**: thumbs en carrusel, deep link WhatsApp `?foto=<id>#comunidad` con auto-scroll, countdown de vida por post, recordar nickname sin default.
- **Storage Supabase (opcional/gratis)**: REST HTTPS sin dependencias (`guardar/leer/borrar/listar`) con fallback a disco; activado por `SUPABASE_STORAGE_URL` + `SUPABASE_SERVICE_KEY` + `SUPABASE_STORAGE_BUCKET`. `serve_recursos` hace streaming desde Storage (Cloudflare cachea). Admin `POST /admin/comunidad/migrar-storage` (idempotente). Probado con mock HTTP local.
- **Sin DeepSeek**: se eliminó la revisión IA y su job; la moderación es **manual**. Panel privado **`/admin/comunidad`** (Basic Auth del dashboard) con fotos/comentarios y botón Eliminar (`POST /admin/comunidad/eliminar` borra fila, comentarios/reportes y archivos). `IA_API_KEY` fuera de `.env.example`.
- **P0 seguridad**: Turnstile fail-closed en producción (sin `TURNSTILE_SECRET` + entorno prod → rechaza escrituras) y aviso por correo al ocultarse un contenido por 8 reportes.
- **Anti "decompression bomb"**: `Image.MAX_IMAGE_PIXELS = 40 MP`; imágenes mayores se rechazan con mensaje amable.
- **Supabase Storage ACTIVADO en local**: bucket privado `comunidad` + `SUPABASE_SERVICE_KEY` (`sb_secret_...`) en `.env`; migración de archivos y lectura remota verificadas. En Render faltan esas 3 vars (la key es secreta, se pone en el dashboard).
- **Deep link `?foto=<id>`**: si la foto no está en la primera página, el feed pagina solo hasta encontrarla (tope 25 páginas) y centra la tarjeta; si expiró, no hay bucle.
- **Estado vacío**: sin fotos se oculta el carrusel y se muestra una tarjeta con logo de cámara SVG + CTA para subir la primera; con ≥1 foto vuelve el carrusel. La foto 7 se desfijó y el purge la eliminará.
- **Responsive tarjetas**: vertical móvil a ancho completo con 24 px de margen (flechas ocultas, swipe); en landscape (`max-height:520px`, cualquier ancho) la sección usa `100svh`, encabezado compacto y tarjeta 2 columnas que llena el alto; imagen `object-fit:contain` (completa, sin recorte), pie compacto y formulario en una fila; flotantes WhatsApp/cotizador ocultos.
- Verificado por API (dedup, consent, alias reservado) y Puppeteer desktop/móvil (0 errores JS salvo 401 de favicon; sin overflow). Pendiente: keys de producción y activar storage.

---

## Sesión: 10 Dic 2026 ✅ — Comunidad SOMA (red social efímera de arquitectura): backend + frontend + menú

### Bitácora del día (act. — integración en portada)
- **Comunidad ahora es sección `#comunidad` en la portada** (después de Proyectos, antes de Trayectoria), no una página aparte. Título: **"Red efímera de arquitectura"** (antes "fotos efímeras"). Menú: `#comunidad` entre Proyectos y Evolución; secciones renumeradas 02–05.
- **Layout carrusel horizontal con ◀ ▶**: cada paquete = foto + alias/caption abajo + panel de comentarios a la derecha con scroll propio (`overflow-y: auto`) y formulario fijo al fondo. Móvil: paquete apilado (foto arriba, comentarios abajo), scroll lateral con flechas.
- `web/comunidad.html` queda como página secundaria (mismo backend); la UI viva es la de la portada.
- Fix móvil: `flex: 1 1 320px` en columna estiraba el header; ancho de paquete `calc(100vw - 110px)` para que quepan las flechas sin recorte; `ENVIAR` full-width en móvil.
- **Portada permanente (fijada)**: nueva columna `comunidad_fotos.fijado`; la foto real de Juan (id 7, "Remodelación de casa en un fraccionamiento de Mérida", alias soma) quedó `fijado=1` → siempre primera y **exenta del purge de 96 h** (también sus comentarios). El feed ordena `fijado DESC, id DESC`. Se borraron las fotos/comentarios de prueba (cuadros de colores). **Contenido real actual**: id 7 (fijada) + id 9 "comedor con escalera"; comentario "muy buena propuesta" en la foto 7.
- **Arrastre con puntero**: `pointerdown/move/up` en `#c-track` con umbral >6 px antes de `setPointerCapture` (misma lección que el carrusel de proyectos: no capturar en `pointerdown` o se rompe el clic de botones). Durante el arrastre se desactiva `scroll-snap`. Además rueda horizontal (trackpad, `deltaX`) mueve el carrusel sin secuestrar el scroll vertical.
- **Efecto de proximidad** (igual que el carrusel de proyectos): al acercar el puntero a los bordes (30% del ancho) el carrusel avanza/retrocede solo con un `requestAnimationFrame` (lerp 0.06); se detiene al centro y en `mouseleave`. Solo en dispositivos no-táctiles; en desktop se fija `scroll-snap-type:none` para no pelear con el avance continuo.
- **Más aire**: paquete reducido de `920px/62vh` a `780px/54vh`, gap entre paquetes 18→22px.
- **Copy / header**: subtítulo → "Comparte la arquitectura que te gusta y haz un comentario."; botón "+ Subir foto" movido **debajo del subtítulo**; badge "Vive 96 horas" movido a la **derecha** (donde estaba el botón). Inputs de alias renombrados a **"Nickname"** con placeholder **"Pon tu pseudónimo"** y sin valor por defecto (se quitó el prefill de localStorage).

### (previo — construcción backend/frontend)
1. **Punto de recuperación**: commit `6b684c9` "estado pre-comunidad" (127 archivos) ANTES de tocar nada. Rollback: `git reset --hard 6b684c9`.
2. **Decisiones de Juan (5)**: alias visible · publicación directa con revisión IA diaria · Fase 1 = solo link en menú (sin teaser en portada) · captcha Turnstile · comentarios también mueren a los 4 días.
3. **Backend `backend/comunidad.py` (~620 líneas)**: pipeline Pillow (verify → WebP q80 máx 1600px → thumb 400px → EXIF/GPS borrado → UUID.webp) en `recursos_graficos/comunidad/`; rate-limits propios (3 fotos/día, 10 coment/h, 5 reports/día por IP); Turnstile server-side (sin secret → dev_mode); revisión IA DeepSeek (`deepseek-chat`, HTTPS 443) con `_claim()` anti doble-trabajo (2 workers gunicorn); purge cada 6 h (>96 h → DB + archivos + huérfanos); correo de aviso vía Brevo a habitarq85@gmail.com. Endpoints: `GET /api/comunidad/{config,fotos,fotos/<id>/comentarios}`, `POST` subida/comentario/reportar, `POST /admin/comunidad/{purge,revision}`.
4. **Integración `server.py`**: import + rutas públicas `/comunidad` y prefijo `/api/comunidad/` (auth Basic solo en `/admin/comunidad/*`); tablas `comunidad_fotos` + `comunidad_comentarios` en `init_db()`; `comunidad.register(app)` + `iniciar_jobs()` al final del módulo.
5. ⚠️ **Lección PostgreSQL (bug que costó debugging)**: en `init_db()`, un `CREATE INDEX` que falla (o cualquier statement en error) **aborta la transacción de todo el bloque** en PG — el `try/except` en Python no evita el rollback; las tablas nuevas creadas en esa misma transacción se perdían silenciosamente (`relation does not exist` al arrancar el endpoint). **Fix**: `conn.commit()` justo después del loop de `CREATE TABLE` y otro tras los índices; cada `except` hace `conn.rollback()` (no `pass`). Causa raíz del fallo: una migración previa había creado `comunidad_fotos` incompleta (solo `id`) → `CREATE INDEX ... (created_at)` falló → transacción abortada → `comunidad_comentarios` (recién creada) se revirtió. Tablas dropeadas y recreadas limpias.
6. **Frontend `web/comunidad.html`** (página nueva, autocontenida): grid de thumbs, lightbox con caption/alias/comentarios/compartir WhatsApp/reportar, modal de subida (drag&drop, preview, honeypot `_h`, Turnstile si hay sitekey), alias persistido en `localStorage`, paginación con cursor, empty state, responsive. **Todo output de usuario vía `textContent`** (anti-XSS). Estilo SOMA: fondo #0a0a0a, acento terracota #d45e2c, JetBrains Mono + Georgia.
7. **Menú**: link "Comunidad → /comunidad" como 6º `<li>` en `.site-nav` de `Pagina Web 6.html` + `nth-child(6)` con `transition-delay: 0.24s`.
8. **`.env.example`**: `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET`, `IA_API_KEY`, `COMMUNITY_SALT`. `Pillow>=10.0` en ambos requirements.
9. **Verificación end-to-end**: upload real → WebP en disco + fila en Supabase ✓ · feed ✓ · comentarios ✓ · reporte ✓ · rate-limit 429 al 4º intento ✓ · Puppeteer (1440×900 + 390×844): 3-4 cards, lightbox abre, comentario se envía (`Comentario enviado ✓`), upload publica (`¡Publicada! ✓`, cards 3→4), link Comunidad en menú (6 items), sin overflow horizontal en móvil, **0 errores JS** (solo el 401 heredado de `/favicon.ico`).
10. **Pendientes para producción**: keys de Turnstile + `IA_API_KEY` + `COMMUNITY_SALT` en Render; storage en disco es efímero en Render → migrar a Supabase Storage (capa ya abstraída en `guardar_bytes`/`borrar_archivo`); Brevo 401 en local por IP no allowlistea (en Render funciona).

### Archivos creados/modificados
- `backend/comunidad.py` — NUEVO. Módulo completo de la comunidad.
- `backend/server.py` — Integración (públicos, tablas, ruta `/comunidad`, register+jobs) + fix transaccional `init_db()`.
- `web/comunidad.html` — NUEVO. Frontend completo.
- `web/Pagina Web 6.html` — Link Comunidad en menú + nth-child(6).
- `.env.example`, `requirements.txt`, `backend/requirements.txt` — Vars nuevas + Pillow.
- `AGENTS.md`, `BITACORA_SOMA.md` — Esta entrada.

### Próxima sesión
- Configurar en Render: `TURNSTILE_*`, `IA_API_KEY`, `COMMUNITY_SALT`.
- Evaluar migración de storage a Supabase Storage antes del deploy (disco efímero en Render).
- Probar revisión IA con DeepSeek real (revisión manual + correo).
- Commit/push de la sesión.

---

## Sesión: 21 Oct 2026 ✅ — Proyecto "Casa Alpha" al carrusel + arreglo del desplazamiento del carrusel en desktop (rueda vs. arrastre)

### Bitácora del día
1. **Petición de Juan**: integrar el proyecto **"Casa Alpha"** al carrusel de proyectos de la web pública (`web/Pagina Web 6.html`).
2. **Recursos entregados** (en `recursos_graficos/`): `Carrusel_Caratula_proyectos/1.1 Casa Alpha` —portada 1672×940 PNG **sin extensión**— y `Carrusel_por_proyecto/Casa Alpha/` con 4 imágenes (*Pasillo principal*, *Recámara*, *Salón familiar*, *Terraza*).
3. **Optimización PNG → WebP** (PIL, `quality=82, method=6`): **13.6 MB → 1.12 MB (−92 %)**. Los PNG originales se conservan. Se renombró `1.1 Casa Alpha` → `1.1 Casa Alpha.png` (sin extensión el navegador no lo servía bien).
4. **Integración**: slide nuevo **al inicio** del carrusel (a la izquierda de Biblioteca FAUADY, como pidió Juan) + entrada `"Casa Alpha"` en `projectAssets` (5 assets: portada + 4 fotos). El modal abre con **5 thumbnails**: 4 en 16:9 y *Terraza* en 3:2 (`t-3-2`).
5. **Bug preexistente del carrusel en desktop**: con `overflow-x: hidden` el strip de 6 slides (2567 px dentro de 1440 px de pantalla) **no tenía forma de recorrerse** — la rueda hacía scroll de página y el efecto de proximidad se quedaba pegado en el borde.
6. **Intento descartado — `overflow-x: auto`**: el contenedor se come la rueda vertical y **la web deja de bajar** al pasar el mouse sobre el carrusel.
7. **Solución final (desktop)**: `overflow-x: hidden` en la base + desplazamiento por JS:
   - **Efecto de proximidad** (ya existía) con **40 px/frame** en los bordes (antes 25).
   - **Arrastre con mouse (nuevo)**: `pointerdown/move/up`, cursor `grab`/`grabbing`, `setPointerCapture` y `dragstart` bloqueado.
   - **Durante el arrastre la proximidad se desactiva** (`hTarget = 0`): ambos escribían `scrollLeft` y se peleaban (el arrastre solo avanzaba 20 px de 480).
8. ⚠️ **Lección clave — `setPointerCapture()` en `pointerdown` rompe el clic**: al capturar el puntero, el evento `click` se dispara sobre el elemento capturador (el slider) y **no sobre el slide** → el `onclick="openModal(this)"` nunca corría y el modal dejaba de abrir. **La captura se activa SOLO al superar 6 px de umbral**: el clic normal sigue llegando al slide y el arrastre no abre nada.
9. **Táctil sin cambios**: el bloque `@media (hover: none)` conserva `overflow-x: auto` + `scroll-snap-type: x mandatory` (swipe nativo con snap).
10. **Verificación con Puppeteer** (1440×900, 834×1112, 390×844, 844×390, 667×375, 800×300, 360×640):
    - Rueda vertical sobre el strip → **la página baja** (el carrusel ya no se come el scroll).
    - Arrastre → `scrollLeft` 0 → **480**.
    - Clic limpio → modal **abierto con 5 thumbs**.
    - Arrastre + clic → el modal **no** abre (correcto).
    - Proximidad → `scrollLeft` **1751/1751**; Casa Alpha queda visible y su modal abre con 5 thumbs.
    - Móvil: vertical 390×844 en columna; landscape 844×390 / 667×375 / 800×300 → **todo cabe**, sin scroll horizontal ni overflow de documento.
    - **0 errores JS** (solo el 401 preexistente de `/favicon.ico`).

### Archivos creados/modificados
- `web/Pagina Web 6.html` — slide Casa Alpha **al inicio** del carrusel, `projectAssets`, CSS de `.slider`, arrastre por JS.
- `recursos_graficos/Carrusel_Caratula_proyectos/Casa Alpha.webp` — NUEVO (328 KB).
- `recursos_graficos/Carrusel_Caratula_proyectos/1.1 Casa Alpha.png` — RENOMBRADO (antes `1.1 Casa Alpha`).
- `recursos_graficos/Carrusel_por_proyecto/Casa Alpha/{Pasillo principal,Recámara,Salón familiar,Terraza}.webp` — NUEVOS (4).
- `scripts_automatizacion/web/agregar_proyecto.py` — NUEVO. Script que convierte a WebP e inserta el proyecto en el carrusel + `projectAssets` en 1 comando.
- `AGENTS.md`, `BITACORA_SOMA.md`, `SOMA_CORE_INDEX.md` — Actualizados (incluye la receta "cómo agregar un proyecto nuevo").

### Próxima sesión
- Revisar en el celular de Juan (A12) que el carrusel se sienta bien al arrastrar con el dedo.
- `/favicon.ico` responde **401** — existe `recursos_graficos/favicon_soma.svg` sin enlazar en la página.
- Decidir si se conservan los PNG originales de Casa Alpha (13.6 MB) o se dejan solo los WebP.
- Commit/push de la sesión (web + WebP + docs).

---

## Sesión: 01 Oct 2026 ✅ — Diagnóstico de la alerta "db caído" (30 sep 22:15) → incidente de latencia de Supabase en us-east-1

### Bitácora del día
1. **Problema de Juan**: le llegó un correo "la base de datos online calló". Ya estaba normal, quería saber qué pasó.
2. **Alerta encontrada** en Brevo: `⚠️ ALERTA SOMA: db caído`, entregada **30 sep 22:15:40** (única de este tipo en el historial).
3. **Causa raíz — incidente EXTERNO de Supabase**: `w91bvbjhqf0f` *"Intermittent latency in Eastern US"* (componente **API Gateway**, región **us-east-1 = la de nuestro pooler** `aws-0-us-east-1.pooler...`), abierto **29 sep 16:26 UTC**, última actualización 30 sep 21:26 UTC (*"signs of improvement"*), **sin resolver** — hoy Supabase aparece *Partially Degraded*.
4. **Cadena técnica**: worker (cron 5 min) → `FAILS_REQUIRED = 2` → fallos ≈22:10 y 22:15 → `psycopg2.connect(..., connect_timeout=5)` (`backend/db.py:48`) expiró por la latencia → fallback SQLite → `/keepwarm` 503 → `countFailure('db')` → alerta. Se recuperó sola; el worker limpia el contador y solo manda **1 correo por incidente**.
5. **Descartado lo nuestro**: Render nunca cayó (si cae, la alerta es "server caído" — no la hubo); sin deploys desde el 21 sep; el keep-warm corre `SELECT 1` real cada 5 min y **el proyecto se recuperó sin reactivarlo a mano** → no estaba pausado por inactividad. Workers de Cloudflare funcionaron exactamente como se diseñaron (detectar y avisar).
6. **Verificación en vivo**: Render `/health` → `ok`/`postgres`; worker `__health` → `ok`; pooler conecta en **1.09 s**, 7 leads intactos; `status.render.com` → *All Systems Operational*.
7. **Decisión de Juan**: **se queda `connect_timeout=5s`** — seguir así, monitoreando mientras dure el incidente de Supabase.

### Archivos creados/modificados
- **Sin cambios en el código** (decisión: mantener el timeout en 5 s).
- `AGENTS.md`, `BITACORA_SOMA.md` — Esta entrada.

### Próxima sesión
- Vigilar: incidente de Supabase sigue abierto → pueden llegar más alertas `db caído` por picos (avisos, no caídas reales).
- Confirmar con Juan que la respuesta al cliente salió con `info@` visible en el campo "De".
- Revisar `volumetria_Casa_Ejemplo.blend` en Blender GUI para verificar visualmente la compactación.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 28 Sep 2026 ✅ — Alias corporativo `info@` en Gmail (envío vía SMTP Brevo) + diagnóstico de alertas "server caído" y límites Render

### Bitácora del día
1. **Problema de Juan**: un cliente usó el cotizador de la web y, al contestarle desde Gmail, el campo "Dec:" decía `habitarq85@gmail.com` en vez de la cuenta empresarial. Cloudflare Email Routing solo reenvía la **recepción** de `info@` hacia habitarq85; no sirve para **enviar**.
2. **Solución — alias "Enviar correo como" en Gmail usando el SMTP de Brevo** (gratis, sin tocar MX ni contratar Google Workspace):
   - Brevo → Settings → SMTP & API → **Generate SMTP Key** (es la contraseña; **NO** es la API key).
   - Gmail → ⚙️ → Ver todos los ajustes → **Cuentas e importación** → "Enviar correo como" → Agregar: `SOMA Taller Virtual <info@soma-arquitectura.com>`.
   - SMTP: servidor `smtp-relay.brevo.com`, puerto **587**, TLS, usuario **`b46ca7001@smtp-brevo.com`**, contraseña = SMTP Key.
   - **Usuario correcto**: el relay dedicado que devuelve `GET /v3/account` → `relay.data.userName`. Con el email de la cuenta (`habitarq85@gmail.com`) o con `info@` da `535 Authentication failed`.
   - Verificación: Gmail manda código a `info@...` → llega reenviado por Cloudflare a la bandeja de habitarq85 → se pega y queda verificado. Alta hecha en la web de Gmail (no en la app).
3. **Prueba end-to-end**: correo con `From: SOMA Taller Virtual <info@...>` → evento **`delivered`** en `GET /v3/smtp/statistics/events` (refuerza la lección del 05 Ago: el 200/`sent` no basta, hay que confirmar `delivered`).
4. **Diagnóstico de los correos "server caído"**:
   - **1 sola alerta en todo el historial**: 26 sep 20:37 (requirió `FAILS_REQUIRED = 2` → fallos ≈ 20:27 y 20:32). Ninguna después → se recuperó sola en <40 min.
   - **No está relacionada con el cotizador**: la cotización BIM del día fue a las **16:16** y la alerta a las **20:37** → **4 h 21 min de diferencia**. La sensación de "llegaron juntos" fue porque ambos correos se **abrieron** el 27 sep a 14:47:40 y 14:47:51 (11 s de diferencia) en la misma bandeja.
   - Alertas "brevo caído" (10-11 sep) = las ya diagnosticadas como falsos positivos por latencia.
   - Verificado hoy: `/health` → `ok`/`postgres` en 1.3–2.0 s, worker `__health`/`__ping` ok, `status.render.com` → *All Systems Operational*. Último deploy nuestro: 21 sep (no hubo push el 26).
5. **Límites Render Free aclarados** (por si se agrega otro proyecto):
   - Las **750 h son por workspace y por mes calendario**, y miden **tiempo de instancia encendida**, no visitas. Keep-warm cada 5 min → ~730 h/mes (margen ~20 h).
   - **Un 2.º servicio Free con keep-warm** sumaría 730 + 730 → cupo agotado hacia el **día 15** y Render **suspende todos** los servicios Free hasta el 1.
   - Otros medidores independientes: **ancho de banda 5 GB/mes** (lo mueven los visitantes; Cloudflare cachea `/`, `/web/*`, `/recursos_graficos/*` con Page Rules → casi todo sale del edge), **CPU 0.1 / RAM 512 MB** con gunicorn `--workers 2 --threads 4` = **8 peticiones simultáneas** (más que eso encola y se siente lento, no suspende), **builds 500 min/mes** (solo con deploys).
6. **Lección de proceso**: el alias corporativo **debimos configurarlo el mismo día en que se creó `info@soma-arquitectura.com`**. Regla nueva: al crear cualquier remitente/servicio nuevo (sender Brevo, alias, buzón, canal), configurar también el **envío** y verificar `delivered`, no solo la recepción.

### Archivos creados/modificados
- **Sin cambios en el código**: fue configuración externa (Gmail + Brevo).
- La **SMTP Key no se guarda en el repo** (vive en Brevo → Settings → SMTP & API). Usuario relay: `b46ca7001@smtp-brevo.com`.
- `AGENTS.md`, `BITACORA_SOMA.md` — Esta entrada.

### Próxima sesión
- Confirmar con Juan que la respuesta al cliente salió con `info@` visible en el campo "De".
- Revisar `volumetria_Casa_Ejemplo.blend` en Blender GUI para verificar visualmente la compactación.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 24 Sep 2026 ✅ — CV Juan José Piña → versión offline autocontenida (imágenes + fuentes embebidas en base64)

### Bitácora del día
1. **Problema de Juan**: al enviar `curriculum_juan_pina.html` por WhatsApp, las imágenes no se veían porque las rutas eran relativas locales (`../recursos_graficos/...`), que no existen en el dispositivo del receptor. El PDF perdía los efectos visuales, así que descartamos esa vía.
2. **Análisis**: el CV usa 26 imágenes (≈8.2 MB, 54 archivos con proyectos sin usar) + 2 fuentes Google (Unbounded + JetBrains Mono). Render Static Site era viable pero añadía dependencia de red; Juan pidió probar **base64 primero**.
3. **Opción elegida — HTML autocontenido**: se generaron **dos** versiones de ida y vuelta hasta quedar 100% offline:
   - `curriculum_juan_pina_offline.html` — 26 imágenes embebidas en base64 (las imágenes ya funcionan sin carpetas). **12.06 MB final**.
   - Tras eso, se embebieron también las **14 @font-face** (Unbounded 300/400/700/900 + JetBrains Mono 300/400/600, subset latin) descargadas de Google Fonts → **cero dependencias externas**, se abre sin internet.
4. **Verificación end-to-end** del offline: 26/26 imágenes embebidas (0 faltantes), 14 @font-face data URI, **0 referencias http(s) externas**, 0 links a Google Fonts → `100% offline: SÍ`. De un solo archivo (sin carpetas), 12.06 MB.
5. **Copias de seguridad**: el HTML original `curriculum_juan_pina.html` quedó intacto (40K). Se creó además un duplicado `curriculum_juan_pina_offline.html` específico para compartir por WhatsApp/correo/USB.

### Archivos creados/modificados
- `Curriculum/curriculum_juan_pina_offline.html` — NUEVO. Versión autocontenida (imágenes + fuentes en base64, 12.06 MB, 0 dependencias externas).
- `Curriculum/AGENTS.md` — Actualizado (sección Archivos + nota de rutas).

### Próxima sesión
- Confirmar que Juan ya lo mandó por WhatsApp y lo abrió en el celular (verificar que las fuentes y colores se ven bien sin internet).
- Opcional: generar también el PDF clásico como backup para quienes prefieran ese formato.
- Considerar si conviene además publicar el CV en Render Static Site como vínculo corto (decisión pendiente de la sesión anterior).

---

## Sesión: 21 Sep 2026 ✅ — Supabase pausado por inactividad + fix keep-warm (detecta fallback SQLite)

### Bitácora del día
1. **Diagnóstico**: Supabase pausó el proyecto free tier por inactividad. El worker keep-warm corría pero NO mantenía la BD viva — la causa raíz era un **círculo vicioso**: Supabase cae → `db.py` falla → cae a SQLite → `_pg_available = False` queda pegado → `/keepwarm` sigue funcionando contra SQLite → Supabase no recibe activity → sigue pausado.
2. **Verificación**: pooler IPv4 respondía `tenant/user postgres.dejojumyyydrlqoegqnf not found` (proyecto pausado). `/health` mostraba `db_backend: sqlite`.
3. **Reactivación**: Juan reactivó el proyecto desde app.supabase.com. Pooler volvió a aceptar conexiones. 10 tablas, leads intactos.
4. **Fix db.py** — reintento automático de PostgreSQL: nueva variable `_last_pg_attempt` + `PG_RETRY_INTERVAL = 300` (5 min). Si estaba en fallback, `_pg_available` se resetea a `None` cada 5 min para reintentar la conexión PG. Ya no queda pegado en SQLite para siempre.
5. **Fix /keepwarm** — retorna **503** con `{"status":"fallback","db":"sqlite"}` si `_use_postgres()` es False. Antes retornaba 200 mentirosamente, engañando al worker.
6. **Fix worker keep-warm** — detecta fallback a SQLite: si `checks.db_backend !== 'postgres'` y `checks.db === 'ok'`, llama a `countFailure('db', ...)`. Además verifica `/keepwarm` directamente: si devuelve 503, también cuenta como fallo. Alerta por correo tras 2 fallos consecutivos.
7. **Deploy**: worker desplegado a Cloudflare (v `7993ca85`); servidor redeployado en Render vía push a GitHub (commit `12a97ac`).
8. **Verificación end-to-end**: `/health` → `db_backend: postgres`; `/keepwarm` → 200 OK; worker `__health` → `db_backend: postgres`. Todo funcionando.

### Archivos modificados
- `backend/db.py` — `import time`, `_last_pg_attempt`, `PG_RETRY_INTERVAL = 300`, reintento automático en `get_connection()`.
- `backend/server.py` — `/keepwarm` retorna 503 si fallback SQLite.
- `workers/keep-warm/src/index.js` — verificación de `db_backend !== 'postgres'` en `checkHealth()` + verificación de `/keepwarm` 503.

### Próxima sesión
- Revisar `volumetria_Casa_Ejemplo.blend` en Blender GUI para verificar visualmente la compactación.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 11 Sep 2026 ✅ — Alerta falsa de Brevo + retry en keep-warm (2 fallos consecutivos)

### Bitácora del día
1. **Aviso recibido de "Brevo caído"**: diagnosticado como **falsa alerta** — pico transitorio de latencia/red entre el worker y la API de Brevo superó el timeout de 15s del chequeo `/health` (server.py:101), marcando `brevo: error` y disparando la alerta por correo. Se recuperó solo en el siguiente ciclo de cron.
2. **Verificación en vivo**: Brevo API responde HTTP 200 en ~0.6s; status.brevo.com *"fully operational"*; Render `/health` y worker → `brevo: ok`; entregas reales del día (delivered 09:15, varios opened) — el envío funciona.
3. **Retry en el worker keep-warm**: ahora se requiere **2 fallos consecutivos** (≈10 min, 2 ciclos) para alertar. Contador `fails_<componente>` persistido en la Cache API; al recuperarse se reinicia y limpia el estado de alerta. Evita falsas alertas por picos aislados.
4. **Deploy**: `npx wrangler deploy` en `workers/keep-warm` → versión `708041fa-b2f6-4937-afb8-ad02bd11f892`. Worker `/__health` verificado `ok` tras el deploy.

### Archivos modificados
- `workers/keep-warm/src/index.js` — `FAILS_REQUIRED = 2`, funciones `countFailure()` y `recovered()`, `checkHealth()` usa el contador en vez de `notify()` directo.

### Próxima sesión
- Si se desea mayor holgura, subir timeout de 15s→30s en el chequeo de Brevo (server.py:101).
- Revisar `volumetria_Casa_Ejemplo.blend` en Blender GUI para verificar visualmente la compactación.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 01 Sep 2026 ✅ — Volumetría compacta con rpack + Reset de conexiones

### Bitácora del día
1. **Volumetría con rpack (rectangle-packer)**: reemplazado el algoritmo BFS manual por `rpack` (MaxRects) para empaquetado óptimo de rectángulos.
   - **Compactación: 41.2% → 91.3%** (bounding box de 439m² → 198m², reducción 55%).
   - **Espacio muerto: 58.8% → 8.7%**.
   - Conexiones contiguas: 30/34 → 28/34 (82%, aceptable).
   - Instalado `rectangle-packer` en Python de Blender: `/home/juan/.local/bin/blender/5.1/python/bin/python3.13 -m pip install rectangle-packer`.
   - Archivo: `scripts_automatizacion/blender/generar_volumetria.py` — nueva función `_layout_por_diagrama()` usa `rpack.pack()` con orden BFS del grafo; fallback BFS si rpack falla.
2. **Botón Reset desconecta nodos**: fix en `web/js/algoritmo.js` — `resetDiagrama()` ahora hace PUT a `/programa/espacio/{id}/relaciones` con `relaciones: []` para todos los espacios, limpiando cada `relacion_directa` en la BD. Antes solo borraba posiciones del diagrama.
3. **Tamaño de círculos proporcional al área**: verificado que el endpoint `/api/diagrama/grafo/<id>` ya calcula `size = 4 × √(área)`. Cochera 30m² → size 21.9, Recámaras 14-16m² → size 15-16.
4. **Servidor Flask** levantado con `bash start_local.sh` (localhost:8080, PID ~16919).

### Archivos modificados
- `scripts_automatizacion/blender/generar_volumetria.py` — `_layout_por_diagrama()` reescrita con `rpack`; import `rpack` agregado; función fallback `_layout_por_diagrama_bfs()`.
- `web/js/algoritmo.js` — `resetDiagrama()` ahora limpia relaciones en BD.

### Próxima sesión
- Revisar `volumetria_Casa_Ejemplo.blend` en Blender GUI para verificar visualmente la compactación.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 31 Ago 2026 (cont. 3) ✅ — Integración de Sverchok (addon paramétrico) + PoC validada y cerrada

### Bitácora del día
1. **Instalado Sverchok 1.4.0** (addon paramétrico de nodos para Blender) en `/home/juan/.config/blender/5.1/scripts/addons/sverchok` (descargado master de `nortikin/sverchok`, ~20MB, formato legacy sin `blender_manifest.toml`, `bl_info` mínimo Blender 3.5). Habilitado vía `bpy.ops.preferences.addon_enable(module='sverchok')` → `ADDON_ENABLED: True`.
   - Advertencia benigna al habilitar: `ValueError: NODE_OT_tree_importer registration error... io_panel_properties PointerProperty no soporta data-block properties` — no impide el addon.
   - Addon roto preexistente `bl_ext.user_default.simple_wall_builder` sigue dando aviso (no bloquea).
   - Entorno: Blender 5.1.1 en `/home/juan/.local/bin/blender/blender`, verificado como usuario `juan`. NO confiar en la ruta `~/Documentos_PROYECTO_SOMA_ltgbvo` del método `bash`; usar rutas absolutas `/home/juan/Documentos/PROYECTO SOMA/`.
2. **PoC de concepto paramétrico PROBADA (validada)**: creé un grafo Sverchok (`SverchCustomTreeType`) con `SvBoxNodeMk2`("Box") enlazado a `SvViewerDrawMk4`, usando el patrón **`node.process()` + `socket.sv_get()`** (NO `tree.update()`, que en modo `--background` no computa ni materializa): leí los **8 vértices** del cubo generado. Confirmado que Sverchok genera geometría paramétrica accesible por script.
3. **Límites encontrados (por eso la PoC se cierra aquí)**:
   - El `SvBoxNodeMk2` NO acepta dimensiones por espacio: `Size` es un `FloatProperty` **escalar** (default 1.0) → siempre cubo unitario 1×1×1. Es un cubo de "divisions", no un volumen arquitectónico.
   - El nodo `SvBoxSolidNode` ("Box (Solid)", con `box_length/width/height` correctos) **requiere FreeCAD** (`sv_dependencies={'FreeCAD'}`, no instalado) → no usable para la volumetría.
   - `SvMatrixApplyJoinNode` ("Matrix Apply to Mesh") + `SvMatrixInNodeMK4` resuelven el problema (Box unitario → matriz de escala/posición → Apply), pero **en modo `--background` sin escena/viewport no computan**: `SvNoDataError: No data passed into socket`. Solo el nodo **fuente** computa con `process()`. `tree.update()` tampoco llena sockets en background.
4. **Decisión de Juan**: **CERRAR la PoC aquí** (opción recomendada). Sverchok queda instalado y validado como capaz de generar geometría paramétrica. La integración completa al pipeline (grafo por espacio ligado a datos SOMA, colección "Paramétrica") se planifica como fase aparte.

### Archivos creados/modificados
- `/home/juan/.config/blender/5.1/scripts/addons/sverchok` — NUEVO. Sverchok 1.4.0 instalado (legacy addon).
- `/home/juan/Documentos/PROYECTO SOMA/scripts_automatizacion/blender/generar_volumetria.py` — SIN cambios (volumetría por espacio ya documentada en sesión cont.2).
- Scripts de prueba en `/tmp/opencode/` (`poc*.py`, `diag*.py`, `insp*.py`, etc.) — solo diagnóstico, fuera del repo.

### Próxima sesión
- (Opcional) Planificar integración de Sverchok al pipeline: grafo por espacio con datos SOMA como inputs (requiere Blender con GUI o `xvfb-run` para materializar en escena — `xvfb-run` NO está instalado, necesita sudo/apt).
- Abrir `output/volumetria_Casa_Ejemplo.blend` → colección "Base": 17 volúmenes por espacio con nombre propio y color de zona, en bloque denso pegados.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 31 Ago 2026 (cont. 2) ✅ — Volumetría por ESPACIO (nombre propio + color por zona) y bloque denso pegadas por conexiones

### Bitácora del día
1. **Volúmenes por espacio, no por zona** (petición de Juan: "los volúmenes tengan nombre, la zona la identifique el color"):
   - Antes: 1 volumen por zona ("Z1 Social"). Ahora: **1 volumen por espacio** con su nombre real ("Sala", "Terraza", "Cochera"...), coloreado con el color de su zona (azul=Social, amarillo=Operativa, rojo=Descanso, naranja=Soporte). Altura = altura de la zona. Verificado en materiales: colors por zona correctos.
   - `_dimensiones_espacio()` calcula largo×ancho por espacio desde su área (proporción 1.5:1). `_generar_posiciones_espacios()` + `_empaquetar_componente()` + `_orden_dfs()` (`grep` en `generar_volumetria.py`).
2. **Bug preexistente de tamaño en `crear_caja`** (contribuía a que no se tocaran): `primitive_cube_add(size=1)` crea un cubo de 1×1×1, pero la escala era `largo/2, ancho/2, altura/2` → **todos los volúmenes a la mitad** y con huecos entre espacios. Fix: `obj.scale = (largo, ancho, altura)` (escala = dimensión deseada). AHORA MIDE LA MITAD: los volúmenes tienen su tamaño real (12.8m vs 6.4m de ancho).
3. **Volúmenes pegados por conexiones** (petición: "estén pegados como se pueda cuando hay conexiones en el grafo"):
   - Enfoque elegido por Juan: **Componentes conexas** → 1 bloque denso único. Los espacios conectados (directa o indirectamente) se empaquetan en franjas y **se tocan entre sí**. Resultado: bloque de ~11.6×21.8m con los 17 espacios pegados; **18/34 conexiones específicas** del grafo quedan físicamente adyacentes (el máximo "como se pueda" de un bloque rectangular sin solaparse, porque los 17 espacios forman UNA sola componente gigante vía Terraza).
   - Nota de diseño: si en el futuro se quiere más % de conexiones tocándose o bloques por zona, hay que cambiar el enfoque (ver pregunta 1 del día).
4. **Diagrama de relaciones ya NO posiciona los volúmenes**: la volumetría "Base" ahora usa empaquetado por componentes conexas (no las posiciones X,Y del diagrama). Las posiciones del diagrama siguen existiendo para la maqueta visual en la UI.

### Archivos creados/modificados
- `scripts_automatizacion/blender/generar_volumetria.py` — MOD. Reescritas `posicionar_zonas`→`_generar_posiciones_espacios` + `_empaquetar_componente` + `_orden_dfs` + `_componentes_conexas` + `_dimensiones_espacio`; `generar_variacion(espacios, estrategia, semilla)` por espacio; `main()` simplificado (ya no usa `agrupar_por_zona` para posicionar). Fix `crear_caja` escala.
- `backend/server.py` — SIN cambios (el endpoint ya lanzaba este script).

### Próxima sesión
- Abrir `output/volumetria_Casa_Ejemplo.blend` → colección "Base": 17 volúmenes con nombre propio y color de zona, en bloque denso pegados.
- Probar el botón "GENERAR VOLUMETRÍA 3D" en la UI (ya probado por endpoint: `running`→`done`, 175KB).
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 31 Ago 2026 (continuación) ✅ — Fix volumetría atorada + volumetría "Base" ahora refleja el diagrama de relaciones

### Bitácora del día
1. **Causa raíz del "se atoró y no generó volumen"** (reporte de Juan): el script de Blender `generar_volumetria.py` **no tenía `import json`** (línea 13-17). Como el botón de la UI siempre envía `--posiciones`, el script hacía `json.load(f)` y fallaba con `NameError: name 'json' is not defined`. El proceso en background fallaba silenciosamente y nunca dejaba el `.blend` — por eso el polling quedaba eterno "generando".
2. **Fix endpoint `/generar_volumetria/<id>`** (server.py): cambiado `subprocess.run(capture_output=True)` → `subprocess.Popen` con salida redirigida a `log_<id>.txt` (evita que el buffer de captura bloquee el hilo daemon) + `start_new_session=True` + timeout 300s. Además se escribe un archivo de estado `status_<id>.json` (`running`/`done`/`error`).
3. **Fix endpoint `/output_existe/<id>`** (server.py): ahora lee `status_<id>.json` y devuelve `estado` real, no solo si existe el `.blend`. Produce `running`/`done`.
4. **Volumetría "Base" ahora refleja el diagrama de relaciones** (el problema de fondo: "veo el volumen pero no la relación con el diagrama"):
   - Causa: el diagrama posiciona **espacios** (claves "1".."17" en BD, que el endpoint `diagrama_grafo` usa como id de nodo), pero la volumetría posiciona **zonas** (Z1-Z5). El código buscaba `str(z)` ("1","2"...) en las posiciones del diagrama y nunca coincidía con las agrupaciones → todas las zonas caían apiladas en el origen.
   - Fix en `generar_volumetria.py`: `main()` construye `zonas_claves = {zona: [claves de sus espacios]}` (de `agrupar_por_zona` que ya guarda `.claves`). Se propaga a `generar_variacion` → `posicionar_zonas`. En la estrategia `diagrama`, cada zona se posiciona en el **centroide** (promedio x,y) de sus espacios presentes en el diagrama, escalado a metros (extensión ≈ 40m) y centrado respecto al centroide global del diagrama.
   - Verificado abriendo el `.blend`: Z1 Social→izquierda, Z2 Operativa→derecha, Z3 Descanso→arriba, Z4 Soporte→abajo, coincidiendo con la disposición del diagrama de prueba. (Los `location` de objeto son 0,0,0; la posición real está en la geometría/bounding box — comportamiento original de `crear_caja`.)
5. **Server local** levantado con `bash start_local.sh` (localhost:8080).

### Archivos creados/modificados
- `scripts_automatizacion/blender/generar_volumetria.py` — MOD. `import json` agregado; función `_centroid_escalado()` (nueva); `posicionar_zonas(..., zonas_claves=None)` con estrategia diagrama por centroide de espacios por zona; `generar_variacion(..., zonas_claves=None)`; `main()` construye `zonas_claves` y lo propaga.
- `backend/server.py` — MOD. `generar_volumetria`: Popen + log + `status_<id>.json`. `output_existe`: lee estado.

### Próxima sesión
- Verificar la volumetría "Base" en el escritorio 3D de Blender (abrir `output/volumetria_Casa_Ejemplo.blend` → colección "Base").
- Probar en la UI el botón "GENERAR VOLUMETRÍA 3D" tras reorganizar nodos del diagrama → el volumen Base debe reflejarlo.
- Rellenar datos de sitio + restricciones normativas en la UI.
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 31 Ago 2026 ✅ — Generador de Volumetría 3D (Blender) + Diagrama de Relaciones con posiciones proporcionales

### Bitácora del día
1. **Pipeline completo de volumetría SOMA**: del programa arquitectónico en SQLite → script de Blender → archivo .blend con volúmenes por zona.
2. **Archivos nuevos**:
   - `scripts_automatizacion/blender/leap_utils.py` — Capa de datos (SQLite local + Supabase REST API).
   - `scripts_automatizacion/blender/generar_volumetria.py` — Script principal de Blender que genera volúmenes 3D con 6 estrategias (compacto, pabellines, lineal, angular, patio, torcido).
   - `biblioteca/normativas/COS_CUS_MERIDA.json` — Datos PMDU de Mérida (COS/CUS por zona).
3. **Nuevas tablas en server.py** `init_db()`: `datos_sitio` y `restricciones_normativas` con endpoints CRUD (GET/PUT). Endpoint `GET /normativas/merida` para el JSON PMDU.
4. **Tamaños de círculos proporcionales a m²**: fórmula `size = 4 × √(area)` en el endpoint `/api/diagrama/grafo/<id>` (server.py:2218). Verificado: Casa Ejemplo → Cochera 30m² = size 21.9, Recámaras 14-16m² = size 15-16.
5. **Posiciones del diagrama → Blender**: el botón "GENERAR VOLUMETRÍA 3D" envía las posiciones de vis-network al backend, que las guarda en un JSON temporal. Blender las lee y las usa para posicionar los volúmenes en la variación "Base". Las demás variaciones usan estrategias aleatorias.
6. **Posiciones del diagrama permanentes**: al cerrar y abrir el diagrama, los nodos permanecen donde se dejaron (guardado en localStorage). Se desactiva la física cuando hay posiciones guardadas.
7. **Botón en algoritmo_soma.html**: sección "Generador de Volumetría 3D" debajo del diagrama de relaciones (aparece en Estación 3). Incluye inputs de variaciones y semilla, polling de completado cada 3s, y aviso visual cuando termina.
8. **Endpoint `/generar_volumetria/<id>`**: ejecuta Blender en background (threading), guarda posiciones del diagrama, genera archivo .blend en `scripts_automatizacion/blender/output/`.
9. **Endpoint `/output_existe/<id>`**: verifica si el .blend ya fue generado para el polling del frontend.
10. **Fix JS**: eliminado bloque `catch` duplicado en `generarVolumetria()` que rompía toda la ejecución del JS y evitaba que se cargaran las tarjetas de proyectos.
11. **`/get_leads` como ruta pública**: necesaria porque el `fetch()` de JavaScript no envía Basic Auth headers automáticamente.

### Archivos creados/modificados
- `scripts_automatizacion/blender/leap_utils.py` — NUEVO. Capa de datos.
- `scripts_automatizacion/blender/generar_volumetria.py` — NUEVO. Script Blender.
- `scripts_automatizacion/blender/__init__.py` — NUEVO. Paquete Python.
- `scripts_automatizacion/blender/output/` — NUEVO. Directorio de salida .blend.
- `biblioteca/normativas/COS_CUS_MERIDA.json` — NUEVO. Datos PMDU.
- `backend/server.py` — 2 tablas nuevas (datos_sitio, restricciones_normativas), 7 endpoints nuevos, fix `import subprocess`, tamaño de círculos proporcional a m², `/get_leads` público.
- `web/algoritmo_soma.html` — Sección de volumetría 3D con inputs y botón.
- `web/js/algoritmo.js` — Funciones `generarVolumetria()`, `toggleVolumetriaSection()`, física del diagrama desactivada con posiciones guardadas, fix catch duplicado.

### Próxima sesión
- Probar generación de volumetría con datos reales (rellenar datos de sitio + restricciones normativas en la UI).
- Migrar tablas nuevas a Supabase (cuando se reestructure la BD).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 25 Ago 2026 ✅ — Menú de navegación minimalista en la web pública (hamburguesa arriba-derecha + panel desplegable sutil)

### Bitácora del día
1. **Servidor local levantado** con el comando de siempre (`systemd-run --user --unit=soma-flask ...` en `localhost:8080`).
2. **Menú de navegación para las 5 secciones** de `web/Pagina Web 6.html`:
   - **Ids ancla agregados**: `#inicio` (hero), `#portafolio`, `#trayectoria`, `#filosofia`, `#servicios`.
   - **Logo minimalista sin fondo circular**: solo 3 líneas finas (1.5px, 20px). Sobre fondos oscuros se ven claras y sobre claras se invierten solas vía `mix-blend-mode: difference`. Al abrirse se transforman en **X terracota** (`var(--accent)` con `mix-blend-mode: normal`) — visible sobre cualquier sección.
   - **Panel desplegable pequeño y sutil** (~125×170px) anclado bajo el botón: fondo `rgba(10,10,10,0.18)` (18% opacidad, ajustado por Juan desde 0.45→0.5→0.25→0.18) + `blur(10px)`, esquinas redondeadas, textos JetBrains Mono 0.62rem uppercase alineados a la derecha. Aparición escalonada de los enlaces.
   - **Posición final**: fijo arriba-derecha (`top: 22px; right: 32px`), con su eje vertical **alineado exactamente con el centro del botón circular Cotizador SOMA** inferior (verificado: diff = 0px). Juan primero lo pidió a la izquierda y luego lo regresó a la derecha.
   - **Enlaces**: Inicio, Proyectos, Evolución, Filosofía, Servicios (Juan pidió quitar "Inicio", lo vio como "logo dinámico" y pidió restaurarlo).
   - **JS**: toggle con `aria-expanded`, scroll suave con `scrollIntoView({behavior:'smooth'})` dentro del contenedor scroll-snap, cierre con Esc / clic fuera / selección. El panel queda bajo los modales (z-index 1550/1600 vs modales 2000+).
3. **Duda sobre Supabase pausada**: Juan recibió correo de advertencia de inactividad. Verificado en vivo que el keep-warm sigue funcionando (`__health` → db ok/postgres, `/keepwarm` → OK). Explicación: huecos cuando Render suspende el servicio al agotar 750 h/mes — no hace falta meter cotizaciones de prueba, el `SELECT 1` cada 5 min ya cuenta como actividad. Pendiente raíz: revisar Usage en Render.
4. **Push a GitHub** (commit `d054c08`, solo `web/Pagina Web 6.html`; los no rastreados quedaron fuera por decisión de Juan).

### Archivos creados/modificados
- `web/Pagina Web 6.html` — CSS del menú (toggle + panel), HTML del botón/nav con ids en secciones, JS de toggle/navegación.

### Próxima sesión
- Verificar el menú en el celular de Juan (A12) y en vivo tras deploy de Render.
- Investigar el límite de horas de Render Free (panel → Usage); decidir plan de pago (~$7 USD/mes) o mover estáticos a Cloudflare Pages.
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 14 Ago 2026 ✅ — Fix carrusel en landscape verificado en celular, efecto imagen+título completado, y servicios/contacto compactos en celular horizontal (incluye push de cotizadores a GitHub y diagnóstico de cold start)

### Bitácora del día
1. **Push a GitHub del trabajo acumulado de cotizadores** (commit `ce7b91d`, solo los 6 archivos modificados — el resto quedó sin rastrear por decisión de Juan). El push falló una vez con `gnutls_handshake() failed: The TLS connection was non-properly terminated` y se resolvió reintentando con `sleep 2`.
2. **Diagnóstico del "constructor" matutino de Render**: la página tardó en cargar mostrando el spinner de Render. Verificado en vivo: worker `soma-keep-warm` (`__health`) → `{status: ok}` con server/db/brevo OK; Render `/health` → HTTP 200 en ~1.5s; wrangler autenticado y cron `*/5 * * * *` configurado. **Los workers de Cloudflare NO están fallando.** Causa más probable: Render Free tier (750 h/mes) — el keep-warm 24/7 consume ~744 h/mes y al agotarse el cupo Render suspende el servicio hasta el siguiente ciclo, produciendo cold start al entrar por la mañana. Sin token de API de Render en `.env` no se puede consultar el uso de horas por CLI.
3. **Fix: carrusel de proyectos cortado en celular horizontal** (reporte de Juan: el carrusel quedaba muy abajo y lo cortaba la parte inferior). Causa: en landscape el slide vertical (150×267) definía la altura del carrusel (~287-307px) que sumada al título (`padding-top: 6vh` inline) excedía el alto del viewport (360-430px). Fix en `@media (max-height: 520px)`:
   - Slide vertical de la sección 2: `150×267` → **`120×200px`**.
   - Sección 2: `justify-content: center !important; padding-top/bottom: 0 !important`.
   - Título: `> div:nth-of-type(2) { padding-top: 0 !important }` (anula el 6vh inline).
   - Verificado con Puppeteer (scroll real en `#main-viewport`, no `scrollIntoView` que se engaña con el scroll-snap): 667×375, 740×360, 844×390, 932×430 → carrusel visible completo (`fits: true`). Desktop/tablet y vertical sin cambios.
   - Commit `bef0557` pusheado a `origin/main`.
4. **Fix carrusel landscape verificado en el celular de Juan (Samsung Galaxy A12)** y pulido del efecto:
   - **Títulos enormes/solapados en landscape ancho** (844/932px): la regla `max-width: 768px` no aplica a anchos mayores, así que el `.slide-title` base (0.65rem) se veía grande. Se añadieron reglas compactas en `@media (max-height: 520px)`: `.slide-title` 0.5rem con fondo oscuro redondeado abajo-izquierda, y el **efecto naranja** `background: var(--accent)` + `opacity: 1` en `.slide.revealed .slide-title`.
   - **Imagen "estática" en landscape ancho**: causa raíz = `@media (hover: none)` dejaba la imagen no-revelada en `grayscale(0.4)/opacity(0.8)`, haciendo imperceptible el cambio al revelar. Fix: en el bloque landscape, `section:nth-of-type(2) .slide img` ahora parte de `grayscale(0.8)/opacity(0.6)` con `transform: scale(0.9)` y `transition` completa (filter+opacity+transform) — el efecto queda idéntico al vertical y laptop. Verificado con estilos computados iguales en 844×390, 667×375 y 390×844.
   - Commit `05c57c9` pusheado a `origin/main`.
5. **Servicios/Contacto compactos en celular horizontal** (reporte de Juan: la sección no cabía completa en su A12 en landscape). Root cause: el contenido apilado (menú 40px + visual 230px + contacto) excedía el alto efectivo del viewport cuando la barra del navegador Android está visible (~300px). Fix en `@media (max-height: 520px)`:
   - `.services-row` en **2 columnas** (`minmax(150px,1fr) 2fr`) con menú a la izquierda y visual a la derecha (antes 1 columna apilada) → ahorra ~44px de alto.
   - **Cotizadores compactos**: `.services-visual` 210px, imagen 150px, `.render-cotizador` padding 6px/10px y `min-height` 200px, h3/rc-sub/rc-opt/rc-mini/rc-total/rc-btn-quote/rc-input reducidos para que el panel quepa dentro del visual sin montarse (BIM 200px, Planos 203px).
   - Verificado con Puppeteer en 800×360, 800×300, 667×375 y 568×320 con los **4 cotizadores abiertos**: contacto cabe (fits), cotizador dentro del visual (`cotEnVisual OK`, sin scroll interno `scrollH < clientH`), sin solapamientos entre h3/rc-sub/rc-grid/rc-block/rc-total/rc-term-hint, sin scroll horizontal, secciones de 360px exactos.
   - Commit `d077a87` pusheado a `origin/main`.

### Archivos creados/modificados
- `web/Pagina Web 6.html` — fix carrusel landscape (3 líneas CSS en `@media (max-height: 520px)`), efecto completo imagen+título, servicios 2 columnas + cotizadores compactos en landscape.
- `AGENTS.md` — Esta entrada.
- `BITACORA_SOMA.md`, `SOMA_SNAPSHOT.md`, `SOMA_CORE_INDEX.md` — Actualizados.

### Próxima sesión
- Revisar en el celular de Juan el fix de servicios/contacto en landscape (A12) tras recargar con Ctrl+Shift+R.
- Investigar el límite de horas de Render Free: revisar en el panel de Render → Usage; si está al tope, evaluar plan de pago de Render (~$7 USD/mes) o mover la parte estática a Cloudflare Pages.
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 13 Ago 2026 ✅ — Cotizadores BIM y Planos alineados en grid (mismo criterio que el de renders) y botón COTIZADOR SOMA robusto en móvil

### Bitácora del día
1. **BIM y Planos convertidos a grid de botones uniformes** (mismo criterio que el cotizador de renders): ambos ahora usan `.rc-grid` con botones del mismo ancho/altura (30px), alineados y dentro del borde.
   - BIM: `.rc-grid-4` (4 columnas) — Tipo de proyecto (4 btns), luego "Disciplina" (span-2) + "Superficie" (span-2) con campo `rc-field rc-span-2` (input+m²).
   - Planos: `.rc-grid` (3 columnas) con `.plano-grid` (gap 6px) — "Tipo de proyecto" (span-2) + campo Superficie (span-1, `rc-cell` input 62×22px), luego 3 btns tipo, luego "Complejidad del proyecto" (span-3), luego 3 btns complejidad.
   - Se corrigió un bug en planos: el primer armado perdió el botón COMERCIAL y excedía el borde (337px). Ahora con "Superficie" en la fila 1 y el campo compacto el panel mide **289px desktop** (dentro de 290) y **292px tablet/móvil** (dentro de 320).
   - `bimSelect` y `planoSelect` ahora usan `data-grp` (como `rcSelect`) para agrupar botones independientemente del contenedor.
   - Verificado en 4 viewports (1366/768/390/480): los 3 cotizadores caben en el contenedor y los botones son uniformes por grupo.
2. **Botón COTIZADOR SOMA robusto en móvil** (reporte de Juan: se veía más ancho que la imagen y tardaba en desaparecer al cambiar de servicio):
   - `.sv-caption` ahora tiene `max-width: 150px; overflow: hidden; box-sizing: border-box; transition: none` + `opacity: 0` + `pointer-events: none` cuando está oculto (`.show` los activa).
   - `.sv-btn` con `max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap` para que el texto nunca desborde los 150px de la imagen (incluso si JetBrains Mono no carga).
   - Regla de refuerzo `.services-visual.cotizador-on .sv-caption { visibility: hidden !important }` — el botón se oculta al instante al entrar a cualquier cotizador, sin depender del JS.
   - `backdrop-filter` eliminado en los breakpoints móviles (768px, 480px y max-height 520px) por lentitud de render en Android.
   - En 480px se redujo el botón a `font-size: 0.45rem; letter-spacing: 1.5px; padding: 7px 8px`.
   - Verificado en 320/360/375/390px: botón 150px = imagen 150px, `scrollWidth=150` (sin desborde), desaparición instantánea (60ms, transición none).

### Archivos creados/modificados
- `web/Pagina Web 6.html` — grids de BIM/Planos, `data-grp` en bimSelect/planoSelect, botón COTIZADOR SOMA robusto, backdrop-filter off en móvil.
- `AGENTS.md` — Esta entrada.
- Scripts de prueba temporales en `recursos_graficos/material_instagram/` eliminados.

### Próxima sesión
- Verificar en el celular de Juan (reporte original: botón ancho y desaparición tardía).
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD.
- Lead magnet — decidir ubicación en página web.

---

## Sesión: 13 Ago 2026 ✅ — Cotizador de renders rediseñado (sin Aéreo, "Nivel de ambientación", tooltips), sección Servicios estática y contacto visible en pantalla

### Bitácora del día
1. **Imagen de servicios recuperó su proporción**: en lugar de estirarse a 420×290 (tamaño de los cotizadores), la imagen ahora se centra en su proporción original (150×210) dentro del contenedor transparente 420×290 (desktop) / 320px alto (móvil). El layout no cambia al alternar servicios.
2. **Contacto visible al final del scroll**: ajustados `section:last-of-type` padding de `8vh 10% 6vh` → `5vh 10% 4vh` y `.contacto-block` margin-top de `clamp(5vh,8vh,12vh)` → `clamp(2vh,4vh,6vh)`. Verificado: con scroll al máximo el contacto queda dentro de pantalla con espacio abajo — desktop 126px, móvil 161px (antes quedaba ~68px fuera de la pantalla porque el scroll-snap dejaba la sección a 194px del top).
3. **Botón "COTIZADOR SOMA" justo debajo de la imagen**: `.sv-caption` se movió DENTRO de `#services-visual` y ahora es `position: absolute; top: calc(50% + 105px)` (borde inferior de la imagen 210px centrada), centrado con `left: 50%; translateX(-50%)`. En los breakpoints móviles la imagen pasa de `height: 100%` (se estiraba a 318px) a `height: 210px` fija para mantener la proporción y dejar el hueco del botón. Solo se muestra en Diseño (índice 0, `toggle('show', index===0)`); en cotizadores queda oculto y no interfiere con el panel (que sobresale ~9px por `overflow: visible`). Verificado: `gapImgBtn = 0px` en desktop y móvil, contacto sigue cabiendo.
4. **Bloque de servicios subido y borde del contenedor transparente**: `section:last-of-type` padding `5vh 10% 4vh` → `1vh 10% 1vh` (desktop) y el breakpoint `max-width: 768px` de `6vh 4% 6vh` → `1vh 4% 2vh`; margen del `.contacto-block` reducido (`clamp(2vh,4vh,6vh)` → `clamp(1vh,2vh,3vh)` desktop; 8vh→4vh, 6vh→3vh, 4vh→2vh en breakpoints móviles). Contacto queda con ~162px de espacio abajo en desktop y ~190px en móvil. El borde de `.services-visual` cambió de `rgba(255,255,255,0.05)` a `transparent` — en Diseño ya no se ve la rejilla; en cotizadores sigue el borde terracota (`border-color: var(--accent)`).
5. **Label bajado, título pegado al menú y contacto con más aire**: `section:last-of-type` padding-top `1vh` → `3vh` (label a 23px del borde, antes 8px). Se eliminó el `<p>` vacío que separaba título y menú, y se corrigieron los selectores `.services-wrapper > div > div:last-child` → `.contacto-block` (la regla daba `margin-top: 45px` y `padding-left: 25px` al `.services-row`, empujando todo el grid hacia abajo). `.services-row` ahora `align-items: start` (antes center) para que el menú quede arriba alineado con el cotizador. Resultado: hueco título→menú 170px→15px, contacto con **242px** de aire abajo (desktop) y **291px** (móvil). Verificado en D5/BIM/Planos/Diseño y viewports 1366/1024/390.
6. **Sección de servicios centrada verticalmente**: `section:last-of-type` cambia de `justify-content: flex-start` → `center` (desktop y breakpoint móvil `padding: 2vh 4%`), logrando espacios superior e inferior **iguales** en los viewports normales: 132px=132px (desktop 768 y tablet 1024), 149px=150px (móvil 390×844), 123px=124px (móvil 480). En landscape (390px de alto) el contenido excede la pantalla y el label queda parcialmente cortado arriba (caso límite preexistente), contacto siempre visible.
1. **Cotizador de renders rediseñado** (petición de Juan): botón AÉREO eliminado (solo INTERIOR/EXTERIOR), "Complejidad" → "Nivel de ambientación" (BÁSICO/MEDIO/ALTO ×0.8/1.0/2.5), botones uniformes estilo calculadora (tipo 2 cols, nivel 3 cols). `RENDER_PRECIOS = { interior: 2500, exterior: 3000 }`.
2. **Tooltips por tipo** (`RENDER_TIPS` + `actualizarTipsRender()`): los tooltips de BÁSICO/MEDIO/ALTO cambian según interior/exterior al hacer clic.
3. **Alturas de cotizadores igualadas**: eliminado `#render-cotizador .rc-block { flex-direction: column }` que hacía el panel de renders 60px más alto. Los 3 paneles miden 290px (desktop) / 292px (móvil).
4. **Contenedor visual de tamaño fijo**: `.services-visual` siempre 420×290 (desktop) / 320px alto (móvil). `.sv-caption` usa `visibility` para reservar espacio sin salto.
5. **Menú y contacto estáticos** al alternar los 4 servicios: verificado en 7 viewports (1366, 1024, 834, 768, 390×844, 844×390, 667×375), sin errores JS ni overflow.
6. **Móvil**: `.rc-opts.four` fijo en `repeat(4, 1fr)` (el wrap a 2 cols hacía el BIM 320px vs 282px), min-height panel 292px.

### Archivos creados/modificados
- `web/Pagina Web 6.html` — rediseño cotizador de renders (HTML+JS+CSS), contenedor visual fijo, breakpoints móvil/landscape.
- `BITACORA_SOMA.md` — Entrada de sesión.

### Próxima sesión
- Revisar el cambio en vivo tras deploy a Render.
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Lead magnet — decidir ubicación en página web

---

## Sesión: 13 Ago 2026 ✅ — Ajustes de cotizadores a medio camino: regla BIM alineada a m², copy D5 a "renders", limpieza de imágenes de servicios

---

## Sesión: 11 Ago 2026 ✅ — Cotizadores D5 + BIM LOD 300 + Planos Ejecutivos: actividades y precios definidos

### Bitácora del día
1. **Cotizador D5 (Visualización) terminado**: botón "VER COTIZACIÓN" con validación de contacto real (correo válido o teléfono ≥10 dígitos), total oculto hasta presionar, POST `/cotizar_perspectivas` → correo a `habitarq85@gmail.com` vía Brevo.
2. **Cotizador BIM LOD 300 (nuevo)** en sección Servicios (index 2 en `changeService`):
   - Precios base por m² (rango bajo del mercado): Vivienda **$90**, Residencial **$110**, Comercial **$130**, Industrial **$150**.
   - Disciplinas: **solo Arquitectura y Estructura, mismo precio, sin MEP**.
   - Descuentos por volumen: >500 m² −5%, >1,000 m² −10%. Tarifa mínima **$12,000 MXN**.
   - Entregable: **solo archivo Revit (RVT)** (se quitó DWG/PDF).
   - Backend: endpoint público **`POST /cotizar_bim`** (espejo de `/cotizar_perspectivas`), correo confirmado (`email: sent`).
3. **Análisis crítico de los cotizadores** (formas de pago y tiempos) + investigación de mercado 2026 (Budgeto MX, Carnet 3D, myarchitectai, ENGINYRING, Arrival 3D, GCC).
4. **Tiempos de entrega actualizados** a referencia de mercado (el compromiso real se cierra en la entrevista de alcance):
   - D5: 3–5 días hábiles/vista · 3–5 vistas 1–2 semanas · 6+ vistas 2–3 semanas.
   - BIM: 2–3 semanas ≤1,000 m² · 3–4 semanas 1,000–3,000 m² · 4–6 semanas >3,000 m².
5. **Esquema de pago dinámico**: **50/50** si total < $15,000; **30/40/30** si ≥ $15,000 (umbral definido por Juan). Solo transferencia.
6. **IVA explícito**: los totales ahora muestran **"+ IVA"** (antes "no incluye IVA" ambiguo).
7. **Verificación**: `/cotizar_bim` probado localmente → `email: sent`, reporte correcto en `backend/reportes/`.
8. **Cotizador PLANOS EJECUTIVOS (nuevo, sin industrial)** en sección Servicios (index 3 en `changeService`; reemplaza a "PLANOS DE ANTEPROYECTO", que se eliminó de la lista):
   - Precios base por m² (validados contra mercado 2026: Arqbeat, Resendiz, Arqzon, PE BIM, Cronoshare Mérida): Vivienda **$130**, Residencia **$160**, Comercial **$190**. **Sin industrial/naves industriales** (decisión de Juan).
   - Complejidad del proyecto: Simple ×0.85 · Estándar ×1.0 · Complejo ×1.6.
   - Descuentos por volumen: >300 m² −5%, >600 m² −10%. Tarifa mínima **$10,000 MXN**.
   - Entregables: planos en **PDF y DWG** (plantas, cortes, fachadas, acabados, carpinterías/cancelería, detalles, especificaciones).
   - Tiempos (referencia): 3–4 semanas ≤300 m² · 4–6 semanas 300–600 m² · 6–8 semanas >600 m².
   - Backend: endpoint público **`POST /cotizar_planos`** (espejo de `/cotizar_bim`).
9. **Estilo visual de los 3 cotizadores (D5, BIM, Planos)**: fondo pasa de negro `#1a1a1a` a **panel semitransparente** `rgba(168,62,24,0.35)` con `backdrop-filter: blur(4px)` (igual que el botón de cotizador del servicio Diseño), con `#services-visual.cotizador-on` transparente para que el blur tome el fondo terracota. Textos que usaban `--accent` (h3, total, botón, hint) reescritos a tono claro `#ffd2bd` para contraste.

### Archivos creados/modificados
- `web/Pagina Web 6.html` — cotizador BIM LOD 300 (HTML+JS), `changeService` index 2, tiempos de mercado, esquema de pago dinámico, "+ IVA", entregable solo RVT.
- `backend/server.py` — endpoint `POST /cotizar_bim` + `public_paths` actualizado.
- `web/Pagina Web 6.html` — cotizador Planos Ejecutivos (HTML+JS), `changeService` index 3, reemplaza a "PLANOS DE ANTEPROYECTO" (eliminado), tiempos de mercado, pago dinámico, + IVA.
- `backend/server.py` — endpoint `POST /cotizar_planos` + `public_paths` actualizado.
- `AGENTS.md`, `BITACORA_SOMA.md`, `SOMA_SNAPSHOT.md`, `SOMA_CORE_INDEX.md` — Actualizados.

### Próxima sesión
- Continuar con la web: revisar los cotizadores en vivo y pulir copy de Servicios.
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Lead magnet — decidir ubicación en página web

---

## Sesión: 07 Ago 2026 ✅ — Rediseño de Servicios e Integración de Mini-Cotizador D5 en Web Local

### Bitácora del día
1. **Reordenamiento**: Mover "VISUALIZACIÓN ARQUITECTÓNICA D5 RENDER" a la posición 2 en la lista de servicios (después de Diseño Arquitectónico).
2. **Mini-Cotizador D5**: Implementado en la zona visual de servicios cuando se selecciona Visualización. Los demás servicios siguen mostrando su imagen correspondiente de forma instantánea.
3. **Precios y Reglas (Ajuste Mérida)**:
   - Base por vista: Interior $2,500, Exterior $3,000, Aéreo $4,500.
   - Complejidad renombrada a tipo de proyecto para mayor claridad: Vivienda (×1.0), Residencia (×1.5), Comercial (×2.0).
   - Paquete de vistas: 3-5 vistas (-10%), 6+ vistas (-15%).
   - Animación opcional: $700/segundo (mínimo 10s).
   - Se removió la distinción por calidad (Estándar/Premium) y el botón directo de WhatsApp a petición del usuario.
4. **Desborde Solucionado**: Corregido bug donde la transición del contenedor `max-width` en desktop provocaba un desborde temporal hacia el borde derecho de la pantalla (ahora la expansión del contenedor es instantánea al hacer clic y la animación del cotizador es únicamente por opacidad fade sin desplazamiento físico).
5. **Términos y condiciones**: Agregada la leyenda legal indicando que la cotización final se confirmará tras la entrevista de alcance.
6. **Validación responsive**: Verificada la maquetación y el cálculo en PC (340px derecha), tablet (baja y ajusta), móvil vertical y horizontal sin scroll horizontal.

### Archivos creados/modificados
- `web/Pagina Web 6.html` — servicios ordenados, HTML/JS/CSS del mini-cotizador D5, fixes responsive.

## Estado del Proyecto
- ✅ **DASHBOARD funcional**: Pipeline completo (3 momentos), expediente, PDFs, métricas, auth.
- ✅ **Cotizadores en web (D5 + BIM LOD 300 + Planos Ejecutivos)**: Servicios muestran mini-cotizadores interactivos con validación de contacto, precio oculto hasta presionar y correo a `habitarq85@gmail.com` vía Brevo.
  - **D5 (Visualización)**: Interior $2,500 · Exterior $3,000 · Aéreo $4,500 por render. Complejidad ×0.8 (Básico)/×1.0 (Medio)/×2.5 (Cargado). Paquete 3-5 renders −10%, 6+ −15%. Endpoint `/cotizar_perspectivas`.
  - **BIM LOD 300**: Vivienda $90 · Residencial $110 · Comercial $130 · Industrial $150/m². Solo Arq/Est (sin MEP), mismo precio. >500 m² −5%, >1,000 m² −10%, mínimo $12,000. Entregable: Revit (RVT). Endpoint `/cotizar_bim`.
  - **Planos Ejecutivos**: Vivienda $130 · Residencia $160 · Comercial $190/m² (**sin industrial**). Complejidad del proyecto ×0.85 (Simple)/×1.0 (Estándar)/×1.6 (Complejo). >300 m² −5%, >600 m² −10%, mínimo $10,000. Entregable: PDF + DWG. Endpoint `/cotizar_planos`.
  - **Tiempos (referencia de mercado)**: D5 3-5 días/render, paquetes 1-3 semanas; BIM 2-6 semanas según m². Compromiso real en entrevista de alcance.
  - **Pago dinámico**: 50/50 si total < $15,000; 30/40/30 si ≥ $15,000. Precios + IVA explícito. Solo transferencia.
- ✅ **Base de datos en Supabase (Pooler IPv4)**: PostgreSQL vía `aws-0-us-east-1.pooler.supabase.com:6543`. Keep-warm cada 5 min con query SQL real (`/keepwarm`).
- ✅ **Fallback local SQLite**: Si Supabase falla, `db.py` usa automáticamente el backup local (`web/EjemploBD/proyectos_arquitectonicos.db`).
- ✅ **Backup diario**: Cron a las 12pm ejecuta `backup_pg_to_sqlite.py` para mantener el SQLite local sincronizado.
- ✅ **Cloudflare Cache**: 3 Page Rules activas (Cache Everything + Edge TTL 2h) para carga instantánea de la web.
- ✅ **Correo del cotizador vía Brevo API**: HTTPS 443 (Render no alcanza SMTP). `BREVO_API_KEY` en `.env` y Render. Free 300 correos/día. Remitente `info@soma-arquitectura.com` verificado.

## ⚠️ LECCIÓN CRÍTICA DE RED (no repetir)
**Render free NO alcanza ciertos servicios externos.** Ya pasó 2 veces:
1. **Supabase IPv6**: Render no enruta IPv6 → `Network is unreachable` (se resolvió con pooler IPv4).
2. **Gmail SMTP (puertos 587/465)**: desde Render dan `timed out` (Gmail bloquea/ralentiza IPs de datacenter).

**Regla:** servicios externos desde Render SIEMPRE por **HTTPS (puerto 443)** — es lo único garantizado. Nunca usar SMTP directo (Gmail) desde Render; usar API de correo por HTTPS (Brevo/Resend).

## Sesión: 05 Ago 2026 ✅ — Monitoreo de salud: /health + alertas automáticas por correo

### Bitácora del día
1. **Motivación**: varias sorpresas del free tier (Supabase pausada, Render, SendGrid, sender no verificado). Se quiso detectar fallas en minutos, no en días.
2. **`GET /health`** (público): chequea servidor + BD (`SELECT 1`, indica postgres/sqlite) + Brevo (`/v3/account`). Devuelve `status: ok` o `degraded`.
3. **`POST /health/alert`** (público, rate-limit 30 min/componente): envía correo de alerta a `habitarq85@gmail.com` vía Brevo.
4. **Worker keep-warm actualizado**: cada 5 min consulta `/health`; si falla algo → alerta por correo (1 vez/30 min vía Cache API); al recuperarse limpia estado. Endpoints manuales `__ping` y `__health`.
5. **Verificado online**: Render `/health` → ok; worker `__health` → ok; alerta de prueba `delivered`.

### Archivos creados/modificados
- `backend/server.py` — endpoints `/health` y `/health/alert`
- `workers/keep-warm/src/index.js` — health check + alertas
- `AGENTS.md`, `BITACORA_SOMA.md` — Actualizados

### ⚠️ LECCIÓN: probar la integración completa, no solo "sin error"
- El flujo completo quedó: **worker (Cloudflare) → /health (Render) → /health/alert (Render) → Brevo → correo**. Cualquier eslabón roto se detecta ahora por el propio sistema.

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

---

## Sesión: 05 Ago 2026 ✅ — Correo Brevo arreglado: sender `info@` no estaba verificado

### Bitácora del día
1. **Diagnóstico**: tras la migración a Brevo (04/08), la web respondía sin error (`email: sent`) pero el correo no llegaba.
2. **Causa raíz**: el sender `info@soma-arquitectura.com` **no estaba verificado** en Brevo. Brevo acepta el POST (201) y **descarta el correo silenciosamente** (`event: error`). Por eso nunca había error en pantalla.
3. **Cómo se detectó**: `GET /v3/smtp/statistics/events` muestra `event: error` con reason *"sender not valid"*. El único sender activo era `habitarq85@gmail.com` (`GET /v3/senders`).
4. **Solución**: dominio autenticado en Brevo (4 registros DNS en Cloudflare: DKIM×2, brevo-code, DMARC + SPF `include:spf.brevo.com`) + sender `info@` creado y validado con **código OTP** (`PUT /v3/senders/2/validate`).
5. **Verificado online**: envío real desde Render (`SOMA-05082026-0352`) → `event: delivered`. Lead de prueba eliminado.

### ⚠️ LECCIÓN (nueva): Brevo no rechaza remitentes no verificados, los descarta
- Brevo devuelve **201 aunque el sender no sea válido** — el correo se pierde en silencio. **Nunca confiar en `status 201` ni en `email: sent` para dar por bueno un envío.**
- Siempre verificar en `GET /v3/senders` que el remitente esté `active: true`, y mirar `GET /v3/smtp/statistics/events` para confirmar `delivered` (no `error`).
- Para crear/verificar un sender por API: `POST /v3/senders` → Brevo envía OTP por email → `PUT /v3/senders/{id}/validate` con `{"otp": 123456}`.

### Archivos creados/modificados
- `AGENTS.md`, `BITACORA_SOMA.md` — Actualizados
- `render.yaml` — Pendiente limpiar SMTP/SendGrid obsoletos

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

---

## Sesión: 04 Ago 2026 ✅ — Correo del cotizador: SendGrid → Brevo

### Bitácora del día
1. **Diagnóstico**: correo del cotizador fallaba online. SendGrid (cuenta free) sin créditos → `401 Maximum credits exceeded`. El lead sí se guarda en BD.
2. **Migración a SMTP Gmail**: `enviar_correo()` reescrito a `smtplib`. Probado localmente OK.
3. **Nuevo fallo online**: Gmail SMTP (587/465) da `timed out` desde Render (Gmail bloquea IPs de datacenter). Documentado en sección LECCIÓN CRÍTICA arriba.
4. **Email público `info@`**: intacto, gestionado por Cloudflare Email Routing → reenvía a `habitarq85@gmail.com`. Independiente del sistema de notificaciones.
5. **Solución final — Brevo API**: `enviar_correo()` usa `POST https://api.brevo.com/v3/smtp/email` (HTTPS 443, `urllib`, sin dependencias). Cuenta free 300 correos/día. Remitente `info@soma-arquitectura.com` verificado.
6. **Verificado online**: `/notificaciones/status` → `conectado: true`. Envío real desde Render → `email: sent`. Lead de prueba eliminado de Supabase (se conservaron los leads reales `Pimay12@hotmail.com`).

### Archivos creados/modificados
- `backend/server.py` — `enviar_correo()` vía Brevo API + `/notificaciones/status` con GET `/v3/account`. Eliminados `_smtp_connect()`, SMTP y SendGrid.
- `.env`, `.env.example` — `BREVO_API_KEY` configurada; SMTP/SendGrid eliminadas
- `AGENTS.md`, `BITACORA_SOMA.md` — Actualizados con lección de red y resolución

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

---

## Sesión: 21 Jul 2026 ✅

### Bitácora del día
1. **Diagnóstico de caída**: Supabase pausó el proyecto gratuito por inactividad. Worker keep-warm no contaba como actividad de BD porque solo pingueaba el API REST.
2. **Reactivación**: Juan resumió el proyecto desde app.supabase.com. Datos intactos.
3. **Keep-warm real**: Endpoint `/keepwarm` con `SELECT 1` agregado a `server.py`. Worker actualizado para pinguear este endpoint.
4. **Backup Supabase→SQLite**: Script `backup_pg_to_sqlite.py` exporta 8 tablas (60 registros) a SQLite local.
5. **Fallback automático**: `db.py` ahora atrapa errores de conexión PostgreSQL y cae a SQLite sin intervención.
6. **Cron diario**: Backup automático cada 12pm.
7. **Push a GitHub**: Render desplegando cambios.

### Archivos creados/modificados
- `backend/backup_pg_to_sqlite.py` — Nuevo
- `backend/db.py` — Fallback PG→SQLite
- `backend/server.py` — Endpoint `/keepwarm`
- `workers/keep-warm/src/index.js` — Ping a `/keepwarm`
- `.env` — DATABASE_URL reactivado
- `AGENTS.md`, `BITACORA_SOMA.md`, `SOMA_CORE_INDEX.md`, `SOMA_SNAPSHOT.md` — Actualizados

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

---

## Sesión: 24 Jul 2026 ✅

### Bitácora del día
1. **10 posts Instagram creados** sobre "Errores comunes en diseño arquitectónico" (serie educativa 1/10 a 10/10).
2. **Formato Editorial Split** (50/50 imagen + texto, barra acento terracota) usado para temas conceptuales.
3. **Imágenes de proyectos propios** reutilizadas (Casa Alina, Casona Cristi, Casa-Taller Roma) + img_tendencias.
4. **PNGs generados**: 10 nuevas imágenes en `publicaciones/` (post_11 a post_20).
5. **Tooling permanente**: `npm run generate` funcionando sin reinstalar Puppeteer.

### Archivos creados/modificados
- `recursos_graficos/material_instagram/post_11_error_contexto.html` — Nuevo
- `recursos_graficos/material_instagram/post_12_error_orientacion.html` — Nuevo
- `recursos_graficos/material_instagram/post_13_error_jerarquia.html` — Nuevo
- `recursos_graficos/material_instagram/post_14_error_iluminacion.html` — Nuevo
- `recursos_graficos/material_instagram/post_15_error_escala.html` — Nuevo
- `recursos_graficos/material_instagram/post_16_error_flexibilidad.html` — Nuevo
- `recursos_graficos/material_instagram/post_17_error_conectividad.html` — Nuevo
- `recursos_graficos/material_instagram/post_18_error_forma_funcion.html` — Nuevo
- `recursos_graficos/material_instagram/post_19_error_instalaciones.html` — Nuevo
- `recursos_graficos/material_instagram/post_20_error_presupuesto.html` — Nuevo
- `recursos_graficos/material_instagram/screenshot.js` — Actualizado (10 nuevos posts)
- `recursos_graficos/material_instagram/publicaciones/` — 10 PNGs nuevos generados

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web
- Programar publicación de serie "10 errores de diseño arquitectónico" en Instagram

---

## Sesión: 06 Jul 2026 ✅

### Bitácora del día
1. **Investigación de tendencias**: Tiny Houses, Cohousing, Coliving, Conversión casa→deptos, Vivienda sustentable. Documentadas tendencias en México/LATAM 2026.
2. **6 posts Instagram creados** con nueva composición "Editorial Split" (50/50 imagen + texto, barra acento terracota) para diferenciar temas conceptuales de posts de proyectos.
3. **Imágenes libres descargadas**: 5 fotos de Unsplash/Pexels para temas conceptuales en `recursos_graficos/img_tendencias/`.
4. **Tooling permanente**: `package.json` + `screenshot.js` instalados en `material_instagram/`. Comando: `npm run generate`. Ya no requiere instalar puppeteer cada vez.
5. **PNGs generados**: 6 imágenes en `publicaciones/` (post_06a a post_10).
6. **CONTENIDO_INSTAGRAM.md actualizado**: Semanas 7-8 agregadas con captions completos.

### Archivos creados/modificados
- `recursos_graficos/material_instagram/post_06a_tiny_houses.html` — Nuevo
- `recursos_graficos/material_instagram/post_06b_tiny_houses.html` — Nuevo
- `recursos_graficos/material_instagram/post_07_cohousing.html` — Nuevo
- `recursos_graficos/material_instagram/post_08_coliving.html` — Nuevo
- `recursos_graficos/material_instagram/post_09_conversion.html` — Nuevo
- `recursos_graficos/material_instagram/post_10_5_formas.html` — Nuevo
- `recursos_graficos/material_instagram/package.json` — Nuevo (tooling)
- `recursos_graficos/material_instagram/screenshot.js` — Nuevo (script)
- `recursos_graficos/img_tendencias/` — 5 imágenes libres
- `Bloque 4/CONTENIDO_INSTAGRAM.md` — Semanas 7-8 + captions
- `AGENTS.md` — Comando actualizado para generar PNGs

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

## Sesión: 03 Jul 2026 ✅

### Bitácora del día
1. **Migración de Render PostgreSQL a Supabase**: Eliminada DB de Render que inyectaba `DATABASE_URL` malformada (`DATABASE_URL=postgresql://...` con key+value concatenado). Código actualizado para hacer stripping del prefijo `KEY=` en `_get_db_url()`.
2. **Problema IPv6**: Supabase free tier solo tiene IPv6 (`2600:1f18:...`). Render no puede enrutar → `Network is unreachable`. Solucionado usando **Supabase Connection Pooler** con IPv4: `aws-0-us-east-1.pooler.supabase.com:6543` con usuario `postgres.dejojumyyydrlqoegqnf`.
3. **render.yaml**: URL actualizada al pooler, quitado `pgbouncer=true` (no válido para psycopg2).
4. **db.py**: `_get_db_url()` ahora prueba `SUPABASE_URL` primero, luego `DATABASE_URL`. Hace stripping automático de `KEY=` prefix. Debug logging de env vars.
5. **server.py**: `init_db()` verifica `SUPABASE_URL` y `DATABASE_URL` para `use_pg`.
6. **Cloudflare Worker keep-warm**: Actualizado para pinguear también `https://dejojumyyydrlqoegqnf.supabase.co` cada 5 min y evitar que Supabase se pause por inactividad.
7. **Token Cloudflare**: Guardado en `.env` (gitignored). Comando deploy: `cd workers/keep-warm && source ../../.env && wrangler deploy`.
8. **Deploy exitoso**: Clientes visibles en dashboard, datos accesibles vía pooler.

### Archivos modificados
- `backend/db.py` — KEY= stripping, debug logging, SUPABASE_URL priority
- `backend/server.py` — use_pg verifica SUPABASE_URL + DATABASE_URL
- `render.yaml` — Pooler URL (IPv4), removed `pgbouncer=true`
- `workers/keep-warm/src/index.js` — Agregado ping a Supabase
- `.env` — URL pooler + Cloudflare token
- `start.sh`, `start_local.sh` — WhatsApp Baileys eliminado (sesiones anteriores)

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

## Sesión: 26 Jun 2026 ✅

### Bitácora del día
1. **Botón Cotizador SOMA en portada**: texto naranja "Cotizador SOMA" debajo de "Taller Virtual de Arquitectura", con fondo negro 40% opacity, padding ajustado, cursor pointer. Llama a `openImmersion()`.
2. **Cache de Cloudflare**: 3 Page Rules configuradas (`/`, `/recursos_graficos/*`, `/web/*`) con Cache Everything + Edge Cache TTL 2h. La web se sirve desde el edge de Cloudflare, eliminando cold start de Render.
3. **`_redirects` creado** (para futura migración a Cloudflare Pages): mapea rutas estáticas directo y APIs proxy a `soma-853c.onrender.com`.

## Sesión: 27 Jun 2026 ✅

### Bitácora del día
1. **Cloudflare Worker keep-warm desplegado**: `soma-keep-warm` con cron `*/5 * * * *` (cada 5 min) que pinguea `soma-853c.onrender.com` para evitar que Render se duerma por inactividad. URL: `https://soma-keep-warm.habitarq85.workers.dev`.
2. **Token Cloudflare creado**: `SOMA Workers Deploy` con permisos `Workers Scripts -> Edit` + `User Details -> Read`. Almacenado localmente para deploy via Wrangler.
3. **Estructura creada**: `workers/keep-warm/wrangler.toml` + `src/index.js`.

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

## Sesión: 26 Jun 2026 ✅

### Bitácora del día
1. **Estación 4 corregida contra PROCESO DE DISEÑO 2.0**: reestructuración completa de 15 cards en `algoritmo_soma.html`:
   - Eliminado: 4.3 "Documento de Intenciones" y 4.15 "Documento de Concepto" (no existen en 2.0)
   - Separado en 2 pasos c/u: Volumetrización+Zonificación → 4.3+4.4, y Ubicación+Accesos → 4.5+4.6
   - Agregados sub-items: 4.8.1-6 (Espacialidad), 4.9.1-8 (Evaluación I), 4.11.1-6 (Configuración), 4.14.1 (Evaluación II)
   - Renombrado: 4.1, 4.2, 4.7, 4.15 según nomenclatura de 2.0
2. **CSS para sub-items**: clases `.stag.sh/sa/sm` con colores de procesador (naranja/azul/morado) para tags en sub-items.
3. **Limpiados rangos numéricos redundantes** en textos OPERA de cards 4.8, 4.9, 4.11, 4.14 para evitar que "4.8.1" apareciera dos veces (en texto y en listado).

### Próxima sesión
- Afinar detalles visuales de Estación 4
- Vincular estaciones 5+ (Modelado, Visualización, Anteproyecto) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación

## Sesión: 24 Jun 2026 ✅

### Bitácora del día
1. **Estación 1 simplificada**: Solo tarjeta 1.1 Contacto (eliminada 1.2 Programa y datos reales inyectados).
2. **Mensaje placeholder**: Cambiado "Sin proyectos activos en Momento 2" → "Sin proyectos registrados."
3. **Lección**: No mezclar cambios visuales con cambios de infraestructura (server.py / fetch). Mantener server.py intacto para evitar romper auth.

## Sesión: 22 Jun 2026 (p.m.) ✅

### Bitácora del día
1. **Barra de progreso global eliminada**: removido marcador de avance por estación (HTML+CSS+JS). Se conserva solo Estación 10 como Control.
2. **Barra de avance en tarjeta de proyecto**: cada proyecto en el selector ahora muestra una barra que se llena de izquierda a derecha (0–100%) con el progreso real del algoritmo. Se actualiza al cargar/guardar progreso vía `calcularProgresoGlobal()` + `actualizarProgresoTarjeta()`.

## Sesión: 22 Jun 2026 (noche) ✅

### Bitácora del día
1. **Diagrama SOMA integrado en Algoritmo (3.4)**: 
   - Botón "ABRIR DIAGRAMA DE RELACIONES" en la tarjeta 3.4 de Station 3 (Análisis).
   - Sección colapsable debajo del step-grid con vis-network (force-directed graph).
   - Carga datos reales desde `/api/diagrama/grafo/<proyecto_id>` (espacios + relaciones).
   - Filtro por zona (Social/Operativa/Descanso/Soporte/Transición).
   - Posiciones guardadas en localStorage, botón Reset, export PNG.
   - Leyenda cromática por zona.
2. **Cambio de proyecto re-renderiza estación activa**: al seleccionar otra tarjeta, la estación visible se actualiza con los datos del nuevo proyecto (incluyendo diagrama si está abierto).

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

## Sesión: 23 Jun 2026 ✅

### Bitácora del día
1. **Corrección doble-codificación JSON en ubicación**: `programa.js` y `server.py` ahora usan columnas directas (`calle_numero`, `colonia`, `ciudad`, `estado_ubic`) en vez de `ubicacion` JSON, eliminando el bug de datos que se perdían al reabrir el modal.
2. **PDFs de expediente y cierre con respuestas A/B descriptivas**: mapeo completo de los 10 pasos de inmersión (step1…step10) con sus opciones (p.ej. `Pregunta 1: B. Cerrada`) tanto en el expediente modal, PDF de expediente y PDF de cierre.
3. **Protección de Momento 2**: el modal PROGRAMA se vuelve de solo lectura en fases `contratado`, `primera_entrega`, `entrega_final` (botones de agregar/eliminar espacios y guardar ocultos).
4. **Botón ELIMINAR en Momento 1**: todas las tarjetas de Candidatos ahora muestran botón ELIMINAR para borrar leads sin inmersión completa o erróneos (p.ej. "Casa del sol").
5. **Refresh robusto**: timeouts de 10s en cada `fetch` y 15s en `App.refresh()` + guard de modal solo en auto-refresh (30s), nunca en manual.
6. **Datos de ubicación como columnas simples**: migración automática en `init_db()` crea `calle_numero`, `colonia`, `ciudad`, `estado_ubic` en `captura_web`; PDFs y expediente leen directo.
7. **Auth básica en Render**: protección HTTP Basic Auth en `/dashboard`, `/algoritmo`, APIs y PDFs. Credenciales por defecto `admin` / `Yucata85` (configurables vía `DASHBOARD_USER` / `DASHBOARD_PASS` en Render). Página pública (`/`, `/web/*`, `/css/*`, `/recursos_graficos/*`, `/backend/*`) sin protección.

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web

## Sesión: 22 Jun 2026 (madrugada) ✅

### Bitácora del día
1. **Expediente simplificado (v1)**: removidos cobros del modal expediente. Orden exacto v1: datos de inmersión → análisis multidimensional → respuestas A/B línea por línea → programa arquitectónico → PDF de expediente.
2. **Respuestas A/B en español**: formato "Pregunta 1: a Fachada abierta", "Pregunta 2: b Privacidad cerrada", etc. con labels descriptivos desde BD.
3. **Ruta PDF expediente**: `/lead/<id>/expediente-pdf` genera HTML imprimible del expediente completo (datos, análisis, respuestas, programa).
4. **DB limpia**: eliminados proyectos 7 (María Torres), 9 (Juan Pérez), 11 (Casa Alina). Único proyecto demo `SOMA-20260622-DEMO` con inmersión completa.
5. **Fix métricas Bloque 01**: `cargarMetrics()` llamado directamente antes de `App.refresh()` en `pagarCobroDirecto` y `avanzar` para evitar que el guard de modal activo bloquee la actualización de KPIs.

### Próxima sesión
- Vincular estaciones 4+ (Conceptualización, Modelado, Visualización) con datos de la BD
- Considerar crear tabla `algoritmo_contenido` para almacenar outputs de cada estación
- Lead magnet — decidir ubicación en página web
- Revisar deploy en Render (soma.onrender.com responde 404 no-server)

### Comandos
```bash
# Servidor (usa .env → Supabase online; fallback automático a SQLite si cae)
./start_local.sh
#   O bien (mismo efecto, con logs en journalctl):
#   systemctl --user stop soma-flask.service
#   systemd-run --user --unit=soma-flask --setenv=DATABASE_URL="$DATABASE_URL" /home/juan/Documentos/PROYECTO\ SOMA/backend/venv/bin/python /home/juan/Documentos/PROYECTO\ SOMA/backend/server.py
#   (cargar antes: set -a; source .env; set +a)

# Logs
journalctl --user -u soma-flask.service -f
tail -f /tmp/soma_flask.log

# Dashboard
http://localhost:8080/dashboard

# Algoritmo
http://localhost:8080/algoritmo

# Verificar qué BD usa el servidor
curl -s http://127.0.0.1:8080/health   # db_backend: postgres (Supabase) o sqlite (fallback)

# Métricas
curl -s "http://127.0.0.1:8080/metrics/bloque01?year=2026&month=6" | python3 -m json.tool

# Expediente PDF
curl -s "http://127.0.0.1:8080/lead/12/expediente-pdf"
```

### Archivos clave
```
web/
├── dashboard.html          # Dashboard 2.0
├── css/
│   ├── dashboard.css       # Estilos oscuros (dark editorial)
│   └── algoritmo.css       # Estilos del Algoritmo SOMA
├── js/
│   ├── api.js              # API calls
│   ├── ui.js               # UI utilities
│   ├── leads.js            # Leads, pipeline, expediente, pagos
│   ├── egresos.js          # Gastos de operación
│   ├── fondos.js           # Fondos de provisión
│   ├── programa.js         # Programa arquitectónico + cotización
│   ├── app.js              # App shell, refresh loop, metrics
│   └── algoritmo.js        # Algoritmo SOMA (tarjetas, diagrama, programa)
├── algoritmo_soma.html     # Algoritmo con tarjetas de proyecto
├── guia_visita.html        # Guía de visita (checklist sitio + ambientales + 6 tópicos)
└── guia_entrevista.html    # (obsoleto, reemplazado por guia_visita)

backend/server.py           # Flask (rutas: leads, cobros, metrics, expediente-pdf, programa/html)
antecedentes/dashboard_v1/  # Dashboard original (referencia)
```

## Flujo de trabajo — Contenido Instagram

### Proceso para crear posts
1. El usuario pide contenido para Instagram (tema, cantidad)
2. Crear cards HTML (800×800px) con identidad visual SOMA:
   - Fondo oscuro `#0a0a0a`, acento terracota `#d45e2c`
   - Tipografía: Georgia (serif) + Courier New (monospace)
   - Imágenes de fondo desde `recursos_graficos/Carrusel_por_proyecto/`
   - Pie con `info@soma-arquitectura.com · soma-arquitectura.com`
3. Guardar en `recursos_graficos/material_instagram/post_XX_tema.html`
4. Generar PNG con Puppeteer (herramienta instalada permanente):
   ```bash
   cd "/home/juan/Documentos/PROYECTO SOMA/recursos_graficos/material_instagram" && npm run generate
   ```
5. Las imágenes quedan en `recursos_graficos/material_instagram/publicaciones/`
6. Entregar captions listos para copiar/pegar

### Para carruseles (varias slides)
- Nombrar: `post_01a_tema.html` (slide 1), `post_01b_tema.html` (slide 2)
- Incluir indicador "1/2", "2/2" y "Desliza →"

### Captions
- Incluir siempre: texto del post + llamada a la acción (pregunta en comentarios)
- Hashtags: #ArquitecturaMérida #ConstruirEnMérida #PrimeraCasa #SOMATallerVirtual + específicos
```
