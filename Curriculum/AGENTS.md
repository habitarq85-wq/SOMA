# AGENTS.md — Curriculum Juan José Piña May

## Propósito
Currículum HTML profesional de Juan José Piña May, Maestro en Arquitectura y fundador de SOMA Taller Virtual de Arquitectura. Documento dual: visualización web + exportación PDF/print-ready.

## Sesión: 24 Sep 2026 ✅ — CV 100% offline autocontenido (imágenes + fuentes en base64) para WhatsApp

### Bitácora del día
1. **Problema de Juan**: al mandar `curriculum_juan_pina.html` por WhatsApp, las imágenes no se veían — el receptor no tiene las carpetas locales `recursos_graficos/`. El PDF perdía el impacto visual (efectos/animaciones), así que descartamos esa vía.
2. **Análisis**: 26 imágenes referenciadas (~8.2 MB) + 2 fuentes (Google Fonts: Unbounded + JetBrains Mono). Render Static Site sería una opción, pero se decidió **primero probar base64** para no depender de internet ni consumir el free tier.
3. **Opción elegida — HTML autocontenido**: la versión offline embebe **26/26 imágenes** en base64 y las **2 fuentes** (14 @font-face: Unbounded w300/400/700/900 + JetBrains Mono w300/400/600, subset latin/latin-ext) → **cero dependencias externas**, se abre sin internet.
4. **Verificación end-to-end**: `curriculum_juan_pina_offline.html` = **12.06 MB**, 26 data-URIs de imagen, 14 @font-face embebidos, **0 referencias http(s) externas**, 0 links a Google Fonts → **offline: SÍ ✅**.
5. Migración reflejada en el AGENTS.md raíz del proyecto (bitácora del 24 Sep).

### Archivos creados/modificados
- `curriculum_juan_pina_offline.html` — NUEVO (12.06 MB, autocontenido offline)
- `AGENTS.md` — Este archivo

## Archivos
- `curriculum_juan_pina.html` — Archivo principal (HTML/CSS/JS autocontenido, con refs relativas a `recursos_graficos/`)
- `curriculum_juan_pina_offline.html` — **Versión offline autocontenida** (12.06 MB): imágenes en base64 + fuentes embebidas. Se comparte por WhatsApp/correo sin perder imágenes.
- `AGENTS.md` — Este archivo

## Diseño gráfico
- **Identidad SOMA**: fondo oscuro `#0a0a0a`, acento terracota `#d45e2c`, papel `#f4f1ee`
- **Fuentes**: Unbounded (headings) + JetBrains Mono (body), cargadas vía Google Fonts
- **Print**: `@media print` con fondo blanco, textos negro/gris, `@page { margin: 0 }` para evitar header del navegador

## Estructura del documento

### Mitad 1 — Datos Profesionales (`#datos`)
1. **Hero**: Retrato `foto juan.jpeg` + nombre + título + filosofía
2. **Línea de tiempo**: 5 nodos (UADY 2004-2010, UNAM 2014-2015, CDMX 2016-2017, Duarte Aznar 2018-2026, SOMA 2026)
3. **Detalles**: Especialidades + Software + Formación complementaria (en página nueva, page-break)
4. **Contacto**: kukulcan85@gmail.com · 999 361 9433 · soma-arquitectura.com · Mérida

### Mitad 2 — Portafolio (`#portafolio`)
5 proyectos con imagen principal + reseña + galería de miniaturas expandible (lightbox):
1. Hotel Telchac — Hospitalidad
2. Casa-Taller Roma — Vivienda/Estudio
3. Casona Cristi — Restauración patrimonial
4. Casa Alina — Vivienda
5. Biblioteca Universitaria — Institucional (nombre display, carpeta `Biblioteca FAUADY`)

## Rutas de imágenes (relativas desde Curriculum/)
- Retrato: `../recursos_graficos/Foto trayectoria/foto juan.jpeg`
- Proyectos: `../recursos_graficos/Carrusel_por_proyecto/{Proyecto}/{imagen}.webp`
- **IMPORTANTE**: La carpeta se llama `Biblioteca FAUADY`, no `Biblioteca Universitaria`

## Datos de contacto (vigentes)
- Email: kukulcan85@gmail.com
- Teléfono: 999 361 9433
- Web: soma-arquitectura.com

## Especialidades listadas
- Diseño arquitectónico residencial y comercial
- Restauración patrimonial y centros históricos
- Visualización arquitectónica fotorealista (D5 Render)
- Modelado BIM (Revit LOD 300)
- Automatización de procesos de diseño

## Software listado
Revit, D5 Render, AutoCAD, Lumion, Photoshop, Agentes de IA

## Formación complementaria
- Normativa mexicana (NOM, NMX, CTO)
- Coordinación de proyectos

## Funcionalidades JS
- **Lightbox**: galería expandible con clic en miniaturas, cierra con Escape/clic fuera
- **Scroll animations**: IntersectionObserver para fade-in/left/right
- **Print**: `beforeprint` listener fuerza visibilidad de elementos con animación

## Consideraciones para imprimir/PDF
- `@page { size: A4; margin: 20mm 18mm 15mm 18mm }` — márgenes directos en la página
- Page break antes de Especialidades (`.details-section.page-break`)
- `page-break-inside: avoid` en `.project-card`
- Imágenes de proyecto: `height: 180px` en print
- Galerías: miniaturas `120×85px` en print, `grayscale(0)`, `opacity: 1` (sin marca de agua)
- Ocultar 6ta imagen de galería en print (`.gallery-thumb:nth-child(6) { display: none }`) — Casona Cristi tiene 6 y se desborda
- Usuario debe desmarcar "Encabezados y pies de página" en el diálogo de imprimir (el header del navegador no se puede ocultar con CSS)

## Cambios realizados 17 Sep 2026
- Foto: `foto juan.jpeg` (la de trayectoria de la web SOMA)
- Especialidades: eliminados volumetría/prototipado y bioclimática/sostenibilidad
- Software: solo Revit, D5 Render, AutoCAD, Lumion, Photoshop, Agentes de IA
- Formación complementaria: Normativa mexicana + Coordinación de proyectos
- Contacto: kukulcan85@gmail.com / 999 361 9433
- Casa-Taller Roma: imagen principal cambiada a Lateral.webp
- Biblioteca: título display "Biblioteca Universitaria" (carpeta sigue siendo "Biblioteca FAUADY")
- Print: márgenes A4, gal Claras sin marca de agua, 6ta imagen ocultada

## Reseñas de proyectos
Las descripciones literarias están en `/home/juan/Escritorio/reseña_render_soma.txt`

## Pendientes
- Verificar exportación PDF en diferentes navegadores
- Ajustar espaciados si el usuario reporta problemas
- Considerar agregar más proyectos o actualizar datos
