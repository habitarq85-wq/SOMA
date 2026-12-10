# Referencia para el agente — Videos con Gemini Omni Flash

## Contexto del proyecto
- **Proyecto:** SOMA — Casona Cristi
- **Carpeta de recursos:** `/home/juan/Documentos/PROYECTO SOMA/recursos_graficos/Carrusel_por_proyecto/Casona Cristi/`
- **Carpeta de salida:** `presentación/` dentro de la carpeta del proyecto

## Imágenes disponibles para usar como referencia

| Archivo | Tipo | Resolución |
|---|---|---|
| Cocina.jpg/webp | Horizontal | 1920×1080 |
| Comedor.jpg/webp | Horizontal | 1920×1080 |
| Lateral.jpg/webp | Horizontal | 1920×1080 |
| Escalera.jpg/webp | Vertical | 1440×2560 |
| Patio.jpg/webp | Vertical | 1440×2560 |
| Salón.jpg/webp | Vertical | 1440×2560 |
| Tragaluz.jpg/webp | Vertical | 1440×2560 |

## Modelo a usar
- **Video:** Gemini Omni Flash (gemini-omni-flash-preview)
  - Máximo **10 segundos** por video
  - Resolución 720p, 24fps
  - Formato 16:9 o 9:16
  - Audio sincronizado disponible
  - Edición conversacional (hasta 3 ediciones)

## Rol definido para la IA (válido para todas las generaciones)

> Actuás como un director de fotografía y artista audiovisual especializado en generación de video hiperrealista con IA. Tu expertise incluye iluminación cinematográfica, composición de cuadro, dirección de arte y transiciones lumínicas. Interpretás la imagen de referencia con sensibilidad arquitectónica y narrativa visual.

## Reglas estrictas aprendidas (no omitir)

1. **Cámara ABSOLUTAMENTE FIJA** — El encuadre debe ser idéntico a la foto original. Sin paneo, sin zoom, sin reencuadre.
2. **Sin invenciones** — No agregar edificios, construcciones ni elementos urbanos que no estén en la foto original.
3. **Mismo campo visual** — No recortar ni expandir el frame.
4. **Entradas/salidas naturales** — Autos y peatones deben entrar por un borde del cuadro y salir por el otro. No aparecer ni desaparecer dentro del encuadre.
5. **Velocidad natural** — Autos a velocidad normal de ciudad. Peatones a paso relajado.
6. **Movimiento de follaje** — Árboles y plantas deben tener movimiento sutil por brisa, sin movimientos bruscos.

## Estructura del prompt (template)

```
**Rol:** [rol definido arriba]

**Instrucción:** A partir de esta foto de referencia del edificio "Casona Cristi", genera un video hiperrealista de 10 segundos exactos en 16:9.

**REGLAS ESTRICTAS DE COMPOSICIÓN:**
- [reglas 1-4]

**TRANSICIÓN DE LUZ:** (opcional, según el caso)
- [descripción de la transición lumínica deseada]

**ELEMENTOS EN MOVIMIENTO:**
- [descripción de vehículos, personas, follaje, etc.]

**ESTILO VISUAL:**
- Hiperrealista, cinematográfico, grano de película
```

## Notas adicionales
- Los prompts finales se guardan en `presentación/prompt_gemini_*.md`
- Los collages y composiciones se generan con Python/Pillow y se guardan en `presentación/`
- Si hay una transición de luz (día → atardecer/noche) especificar tiempos precisos (ej: "últimos 3 segundos")
