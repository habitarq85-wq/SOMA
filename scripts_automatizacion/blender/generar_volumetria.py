"""
generar_volumetria.py — Generador de volumetría SOMA para Blender.

Lee datos del programa arquitectónico (SQLite o Supabase) y genera
volúmenes3D organizados por zona SOMA con variaciones aleatorias.

Uso:
  blender --background --python generar_volumetria.py -- --proyecto 21
  blender --background --python generar_volumetria.py -- --proyecto 21 --supabase
  blender --background --python generar_volumetria.py -- --proyecto 21 --variaciones 5 --semilla 42
"""

import sys
import os
import json
import math
import random
import time
import itertools
import rpack

# ── Parsear argumentos después de -- ────────────────────────────────

def parse_args():
    args = sys.argv
    if '--' not in args:
        return {}
    raw = args[args.index('--') + 1:]
    parsed = {}
    i = 0
    while i < len(raw):
        if raw[i].startswith('--'):
            key = raw[i][2:]
            if i + 1 < len(raw) and not raw[i + 1].startswith('--'):
                parsed[key] = raw[i + 1]
                i += 2
            else:
                parsed[key] = True
                i += 1
        else:
            i += 1
    return parsed

# ── Importar bpy (solo funciona dentro de Blender) ──────────────────

try:
    import bpy
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

# ── Importar leap_utils ─────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from leap_utils import (
    LeapData, calcular_huella_con_restricciones,
    ZONA_COLOR, ZONA_NOMBRE, ZONA_ALTURA,
)


# ── Configuración de paths ──────────────────────────────────────────

PROYECTO_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, '..', '..'))
DEFAULT_DB = os.path.join(PROYECTO_DIR, 'web', 'EjemploBD', 'proyectos_arquitectonicos.db')


# ── Funciones de Blender ────────────────────────────────────────────

def limpiar_escena():
    """Elimina todos los objetos de la escena."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def crear_coleccion(nombre):
    """Crea una colección, la hace activa. Retorna la colección."""
    if nombre in bpy.data.collections:
        col = bpy.data.collections[nombre]
    else:
        col = bpy.data.collections.new(nombre)
        bpy.context.scene.collection.children.link(col)
    return col


def activar_coleccion(col):
    """Hace que una colección sea la activa para nuevos objetos."""
    for c in bpy.context.scene.collection.children:
        c.hide_render = True
    col.hide_render = False
    # Desseleccionar todo y seleccionar la colección
    bpy.ops.object.select_all(action='DESELECT')
    for obj in col.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = col.objects[0] if col.objects else None


def crear_caja(nombre, largo, ancho, altura, color_rgb, posicion=(0, 0, 0)):
    """
    Crea un cubo (caja) en Blender con el color y tamaño dados.

    Args:
        nombre: Nombre del objeto
        largo: Dimensión X
        ancho: Dimensión Y
        altura: Dimensión Z
        color_rgb: Tupla (r, g, b) con valores 0-1
        posicion: Tupla (x, y, z) de la posición base
    """
    bpy.ops.mesh.primitive_cube_add(size=1, location=posicion)
    obj = bpy.context.active_object
    obj.name = nombre

    # Escalar a las dimensiones deseadas.
    # OJO: primitive_cube_add(size=1) crea un cubo de 1x1x1, por lo que la
    # escala debe ser igual a la dimensión deseada (no /2) para que el volumen
    # mida largo x ancho x altura reales. Antes se pasaba /2 y todos los
    # volúmenes salían a la mitad, dejando huecos entre espacios conectados.
    obj.scale = (largo, ancho, altura)
    bpy.ops.object.transform_apply(scale=True)

    # Material con color SOMA
    mat = bpy.data.materials.new(name=f"Mat_{nombre}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs[0].default_value = (*color_rgb, 1.0)  # Base Color
        bsdf.inputs[4].default_value = 0.3  # Roughness
    obj.data.materials.append(mat)

    return obj


def _dimensiones_espacio(area, altura):
    """Calcula largo×ancho (metros) para un espacio dado su área y altura."""
    area = max(float(area or 0), 4.0)
    ratio = 1.5  # proporción largo/ancho típica
    largo = math.sqrt(area * ratio)
    ancho = area / largo
    return largo, ancho


def _componentes_conexas(espacios):
    """
    Devuelve lista de componentes conexas (listas de espacios) según las
    adyacencias definidas en relacion_directa. Los espacios sin conexión
    forman su propia componente de un solo elemento.
    """
    ady = {}
    for e in espacios:
        ady[e['clave']] = set(e.get('relaciones', []) or [])
    visitados = set()
    componentes = []
    for e in espacios:
        if e['clave'] in visitados:
            continue
        comp = []
        cola = [e['clave']]
        visitados.add(e['clave'])
        while cola:
            c = cola.pop(0)
            esp = next((s for s in espacios if s['clave'] == c), None)
            if esp is not None:
                comp.append(esp)
            for vecino in ady.get(c, set()):
                if vecino not in visitados and any(s['clave'] == vecino for s in espacios):
                    visitados.add(vecino)
                    cola.append(vecino)
        componentes.append(comp)
    return componentes


def _orden_dfs(comp_espacios):
    """
    Ordena los espacios de una componente para que los que están conectados
    queden contiguos (recorrido DFS sobre el grafo local de la componente).
    """
    if len(comp_espacios) == 1:
        return list(comp_espacios)
    cc = {e['clave']: e for e in comp_espacios}
    ady = {}
    for e in comp_espacios:
        ady[e['clave']] = [c for c in (e.get('relaciones') or []) if c in cc]
    # Nodo con más conexiones como raíz
    orden = []
    visitados = set()

    def dfs(inicio):
        pila = [inicio]
        while pila:
            c = pila.pop()
            if c in visitados:
                continue
            visitados.add(c)
            orden.append(cc[c])
            for v in ady.get(c, []):
                if v not in visitados:
                    pila.append(v)

    # Empezar por el más conectado; luego cubrir cualquier nodo aislado
    inicio = max(ady, key=lambda k: len(ady[k])) if ady else next(iter(cc), None)
    if inicio:
        dfs(inicio)
    for e in comp_espacios:
        if e['clave'] not in visitados:
            dfs(e['clave'])
    return orden


def _empaquetar_componente(comp_espacios, dimensiones):
    """
    Empaqueta una componente en un bloque compacto por franjas (filas).
    Cada fila alinea espacios en X tocándose; las filas se apilan en Y.
    Devuelve dict {clave: (x_centro, y_centro)}.
    """
    orden = _orden_dfs(comp_espacios)
    max_ancho_fila = 12.0  # ancho objetivo de cada franja en X
    fila = []
    ancho_fila_actual = 0.0
    filas = []
    alturas_fila = []

    for esp in orden:
        largo, ancho = dimensiones[esp['clave']]
        # Orientar: usar la dimensión mayor en el eje X de la franja cuando convenga
        if ancho > largo:
            largo, ancho = ancho, largo
        if fila and ancho_fila_actual + largo > max_ancho_fila:
            filas.append(fila)
            fila = []
            ancho_fila_actual = 0.0
        fila.append((esp, largo, ancho))
        ancho_fila_actual += largo
    if fila:
        filas.append(fila)

    posiciones = {}
    y_offset = 0.0
    for fila in filas:
        x_offset = 0.0
        ancho_mayor = max((a for _, _, a in fila), default=0.0)
        for esp, largo, ancho in fila:
            cx = x_offset + largo / 2.0
            cy = y_offset + ancho / 2.0
            posiciones[esp['clave']] = (cx, cy)
            x_offset += largo  # pegados: sin gap
        y_offset += ancho_mayor  # apilar filas (tocándose)
    return posiciones


def _generar_posiciones_espacios_compacto(espacios, dimensiones):
    """Empaqueta por componentes conexas en bloques compactos (sin grafo)."""
    componentes = _componentes_conexas(espacios)
    posiciones = {}
    span_y = 0.0
    for comp in componentes:
        comp_pos = _empaquetar_componente(comp, dimensiones)
        # Desplazar cada bloque para que las componentes no se solapen
        max_y = max((y for _, y in comp_pos.values()), default=0.0)
        for k, (x, y) in comp_pos.items():
            posiciones[k] = (x, span_y + y)
        span_y += (max_y + 2.0)
    return posiciones


def _generar_posiciones_espacios(espacios, estrategia, semilla):
    """
    Calcula posiciones (x, y) para cada espacio según la estrategia.
    - 'base'/'compacto': componentes conexas empaquetadas en bloques.
    - 'pabellines'/'lineal': cada espacio en fila separada.
    - 'angular': en L.
    - 'patio': en anillo.
    - 'torcido': compacto con desplazamiento sinusoidal.
    Devuelve dict {clave: (x_centro, y_centro)}.
    """
    random.seed(semilla)
    dimensiones = {}
    for e in espacios:
        esc = next(s for s in espacios if s['clave'] == e['clave'])
        altura = ZONA_ALTURA.get(int(e.get('zona') or 5), 2.8)
        dimensiones[e['clave']] = _dimensiones_espacio(e.get('area') or 0, altura)

    if estrategia in ('base', 'compacto'):
        return _generar_posiciones_espacios_compacto(espacios, dimensiones)

    elif estrategia == 'angular':
        posiciones = {}
        mitad = len(espacios) // 2
        x = y = 0.0
        for i, e in enumerate(espacios):
            largo, ancho = dimensiones[e['clave']]
            if i < mitad:
                posiciones[e['clave']] = (x + largo / 2, ancho / 2)
                x += largo
            else:
                posiciones[e['clave']] = (largo / 2, y + ancho / 2)
                y += ancho
        return posiciones

    elif estrategia == 'patio':
        posiciones = {}
        n = len(espacios)
        radio = 8.0
        for i, e in enumerate(espacios):
            largo, ancho = dimensiones[e['clave']]
            ang = 2 * math.pi * i / n if n else 0
            posiciones[e['clave']] = (radio * math.cos(ang), radio * math.sin(ang))
        return posiciones

    elif estrategia == 'torcido':
        posiciones = {}
        x = 0.0
        for i, e in enumerate(espacios):
            largo, ancho = dimensiones[e['clave']]
            posiciones[e['clave']] = (x + largo / 2, 1.5 * math.sin(i * 0.8))
            x += largo
        return posiciones

    else:  # 'pabellines' / 'lineal' / default
        posiciones = {}
        x = 0.0
        for e in espacios:
            largo, ancho = dimensiones[e['clave']]
            posiciones[e['clave']] = (x + largo / 2, ancho / 2)
            x += largo + 0.5
        return posiciones


def _crear_volumen_espacio(e, pos):
    """
    Crea la caja volumétrica para un espacio, con su nombre y el color de su zona.
    """
    altura = ZONA_ALTURA.get(int(e.get('zona') or 5), 2.8)
    largo, ancho = _dimensiones_espacio(e.get('area') or 0, altura)
    zona = int(e.get('zona') or 5)
    color = ZONA_COLOR.get(zona, (0.5, 0.5, 0.5))
    nombre = (e.get('espacio') or e.get('clave') or 'Espacio').strip()
    x, y = pos
    return crear_caja(nombre, largo, ancho, altura, color, (x, y, altura / 2))


def _escalar_diagrama_a_metros(posiciones_diagrama, area_construida):
    """
    Convierte las posiciones del diagrama (píxeles de vis-network) a metros.

    Escala uniforme que conserva la forma (aspect-ratio) real de la
    distribución dibujada por el usuario: la extensión mayor del diagrama se
    mapea a un bloque cuyo tamaño es proporcional al área construida total,
    y el resultado se centra en el origen.

    Devuelve dict {clave: (x_m, y_m)} con el centroide de cada círculo.
    """
    claves = [k for k, v in posiciones_diagrama.items() if v]
    if not claves:
        return {}

    xs = [posiciones_diagrama[k]['x'] for k in claves]
    ys = [posiciones_diagrama[k]['y'] for k in claves]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    span_x = maxx - minx or 1.0
    span_y = maxy - miny or 1.0

    # Objetivo: que el bloque quede con área acorde al programa (con holgura
    # para los pasillos/proporciones) conservando la proporción X:Y del dibujo.
    objetivo = math.sqrt(max(float(area_construida or 0), 4.0)) * 1.35
    escala = objetivo / max(span_x, span_y)

    cx = (minx + maxx) / 2.0
    cy = (miny + maxy) / 2.0

    return {
        k: ((posiciones_diagrama[k]['x'] - cx) * escala,
            (posiciones_diagrama[k]['y'] - cy) * escala)
        for k in claves
    }


def _bordes(centro, largo, ancho):
    """Devuelve (x_min, x_max, y_min, y_max) del rectángulo centrado en centro."""
    x, y = centro
    return (x - largo / 2, x + largo / 2, y - ancho / 2, y + ancho / 2)


def _overlap(eje, a, b):
    """
    Penetración real entre dos rectángulos (escala sobre el centro).
    Devuelve (penetración, dirección): dirección es el vector unitario
    (en X o en Y, según el eje de MENOS penetración) por el que conviene
    separar los rectángulos para deshacer el solape de forma mínima.
    """
    # Proyección y centro de cada rectángulo
    (ax_min, ax_max, ay_min, ay_max) = a['bordes']
    (bx_min, bx_max, by_min, by_max) = b['bordes']

    ox = min(ax_max, bx_max) - max(ax_min, bx_min)
    oy = min(ay_max, by_max) - max(ay_min, by_min)
    if ox <= 0 or oy <= 0:
        return 0.0, (0.0, 0.0)

    dx = (bx_min + bx_max) / 2.0 - (ax_min + ax_max) / 2.0
    dy = (by_min + by_max) / 2.0 - (ay_min + ay_max) / 2.0

    # Separar por el eje de menor penetración para el desplazamiento mínimo
    if ox < oy:
        dirx = 1.0 if dx >= 0 else -1.0
        return ox, (dirx, 0.0)
    else:
        diry = 1.0 if dy >= 0 else -1.0
        return oy, (0.0, diry)


def _layout_por_diagrama(espacios, dimensiones, posiciones_diagrama,
                         gap=0.001):
    """
    Empaqueta volúmenes usando rectangle-packing (rpack) para minimizar
    el bounding box. El diagrama de relaciones se usa como ORDEN de empaquetado
    y para definir la dirección de compactación.

    Pipeline:
      1. Escalar diagrama a metros → centroides ancla.
      2. Determinar orden de empaquetado desde el grafo (BFS desde nodo más conectado).
      3. Ejecutar rpack con ese orden → posiciones compactas.
      4. Centrar resultado sobre el centroide del diagrama.
      5. Barrido VPSC para eliminar solapes residuales.

    Devuelve dict {clave: (x_centro, y_centro)} en metros.
    """
    if not posiciones_diagrama:
        return {}

    anclas = _escalar_diagrama_a_metros(posiciones_diagrama,
                                        sum(float(e.get('area') or 0) for e in espacios))
    if not anclas:
        return {}

    # --- Construir grafo de adyacencia ---
    claves_espacios = {e['clave'] for e in espacios}
    ady = {e['clave']: set() for e in espacios}
    for e in espacios:
        k = e['clave']
        for v in (e.get('relaciones') or []):
            if v in claves_espacios and v != k:
                ady[k].add(v)
                ady[v].add(k)

    # --- Orden BFS desde nodo más conectado (respeta topología del grafo) ---
    raiz = max(ady, key=lambda k: len(ady[k]))
    from collections import deque
    orden_bfs = []
    visitado = set()
    cola = deque([raiz])
    visitado.add(raiz)
    while cola:
        nodo = cola.popleft()
        orden_bfs.append(nodo)
        for vecino in sorted(ady[nodo]):
            if vecino not in visitado:
                visitado.add(vecino)
                cola.append(vecino)
    # Agregar los que no estén en el grafo
    for e in espacios:
        if e['clave'] not in visitado:
            orden_bfs.append(e['clave'])

    # --- Preparar datos para rpack (enteros en decímetros para precisión) ---
    SCALE = 10  # metros → decímetros (rpack requiere enteros)
    clavesOrden = [k for k in orden_bfs if k in dimensiones]
    sizes = []
    for k in clavesOrden:
        w, h = dimensiones[k]
        sizes.append((max(1, round(w * SCALE)), max(1, round(h * SCALE))))

    # --- Empaquetar con rpack ---
    try:
        positions = rpack.pack(sizes)
    except rpack.PackingImpossibleError:
        # Si rpack no puede, caer al método BFS original
        return _layout_por_diagrama_bfs(espacios, dimensiones, posiciones_diagrama, gap)

    # --- Convertir a coordenadas centrales en metros ---
    packed = {}
    for i, clave in enumerate(clavesOrden):
        x_ll, y_ll = positions[i]  # esquina inferior-izquierda (decímetros)
        w, h = dimensiones[clave]
        # Centro = esquina inf-izq + mitad del tamaño
        cx = x_ll / SCALE + w / 2
        cy = y_ll / SCALE + h / 2
        packed[clave] = [cx, cy]

    # --- Centrar sobre el centroide del diagrama ---
    diagrama_cx = sum(a[0] for a in anclas.values()) / len(anclas)
    diagrama_cy = sum(a[1] for a in anclas.values()) / len(anclas)
    packed_cx = sum(v[0] for v in packed.values()) / len(packed)
    packed_cy = sum(v[1] for v in packed.values()) / len(packed)
    off_x = diagrama_cx - packed_cx
    off_y = diagrama_cy - packed_cy
    for k in packed:
        packed[k][0] += off_x
        packed[k][1] += off_y

    return {k: tuple(v) for k, v in packed.items()}


def _layout_por_diagrama_bfs(espacios, dimensiones, posiciones_diagrama,
                              gap=0.001):
    """Fallback BFS cuando rpack falla."""
    if not posiciones_diagrama:
        return {}

    anclas = _escalar_diagrama_a_metros(posiciones_diagrama,
                                        sum(float(e.get('area') or 0) for e in espacios))
    if not anclas:
        return {}

    claves_espacios = {e['clave'] for e in espacios}
    ady = {e['clave']: set() for e in espacios}
    for e in espacios:
        k = e['clave']
        for v in (e.get('relaciones') or []):
            if v in claves_espacios and v != k:
                ady[k].add(v)
                ady[v].add(k)

    nodos = {}
    for e in espacios:
        k = e['clave']
        largo, ancho = dimensiones[k]
        nodos[k] = {
            'pos': [0.0, 0.0],
            'ancla': list(anclas.get(k, (0.0, 0.0))),
            'w': largo,
            'h': ancho,
        }

    def recomputar_bordes(nodo):
        nodo['bordes'] = _bordes(nodo['pos'], nodo['w'], nodo['h'])

    def hay_solape_con_otro(nodo, excluidos):
        for clave, m in nodos.items():
            if clave in excluidos or m is nodo:
                continue
            if m['pos'][0] == 0.0 and m['pos'][1] == 0.0 and clave not in colocado:
                continue
            p, _ = _overlap('check', nodo, m)
            if p > 1e-6:
                return True
        return False

    colocado = set()

    def colocar_nodo(clave, posicion):
        nodos[clave]['pos'] = list(posicion)
        recomputar_bordes(nodos[clave])

    def intentar_alrededor(padre_clave, hijo_clave, dir_x, dir_y):
        pw, ph = nodos[padre_clave]['w'], nodos[padre_clave]['h']
        hw, hh = nodos[hijo_clave]['w'], nodos[hijo_clave]['h']
        px, py = nodos[padre_clave]['pos']

        cardinales = [
            ( 1,  0, (pw + hw) / 2 + gap,  0),
            (-1,  0, (pw + hw) / 2 + gap,  0),
            ( 0,  1,  0, (ph + hh) / 2 + gap),
            ( 0, -1,  0, (ph + hh) / 2 + gap),
        ]
        mag = math.hypot(dir_x, dir_y)
        if mag > 1e-9:
            cardinales.sort(key=lambda c: -(c[0]*dir_x + c[1]*dir_y) / mag)

        excluidos = colocado | {hijo_clave}
        for cx, cy, dx, dy in cardinales:
            if cx != 0:
                nx = px + cx * ((pw + hw) / 2 + gap)
                ny = py
            else:
                nx = px
                ny = py + cy * ((ph + hh) / 2 + gap)
            nodos[hijo_clave]['pos'] = [nx, ny]
            recomputar_bordes(nodos[hijo_clave])
            if not hay_solape_con_otro(nodos[hijo_clave], excluidos):
                return True
        return False

    raiz = max(ady, key=lambda k: len(ady[k]))
    colocar_nodo(raiz, anclas.get(raiz, (0.0, 0.0)))
    colocado.add(raiz)
    from collections import deque
    cola = deque([raiz])
    while cola:
        padre = cola.popleft()
        for hijo in sorted(ady[padre]):
            if hijo in colocado:
                continue
            dir_x = anclas.get(hijo, (0, 0))[0] - nodos[padre]['pos'][0]
            dir_y = anclas.get(hijo, (0, 0))[1] - nodos[padre]['pos'][1]
            if abs(dir_x) < 1e-9 and abs(dir_y) < 1e-9:
                dir_x, dir_y = 1.0, 0.0
            if intentar_alrededor(padre, hijo, dir_x, dir_y):
                colocado.add(hijo)
                cola.append(hijo)

    return {k: (n['pos'][0], n['pos'][1]) for k, n in nodos.items()}


def _generar_posiciones_por_grafo(espacios, dimensiones, posiciones_diagrama):
    """
    Empaqueta los espacios respetando a la VEZ:
      - los centroides de los círculos del diagrama de relaciones (posiciones),
      - las conexiones del grafo (los conectados quedan PEGADOS),
      - y sin solapamientos entre volúmenes.

    Usa el modelo de fuerzas `_layout_por_diagrama`. Si no hay posiciones del
    diagrama, cae al empaquetado compacto por componentes conexas.

    Devuelve dict {clave: (x_centro, y_centro)}.
    """
    if posiciones_diagrama:
        pos = _layout_por_diagrama(espacios, dimensiones, posiciones_diagrama)
        if pos:
            return pos
    return _generar_posiciones_espacios_compacto(espacios, dimensiones)


def generar_variacion(nombre_coleccion, espacios, estrategia, semilla, posiciones_diagrama=None):
    """Genera una variación completa de volumetría (un volumen por espacio)."""
    col = crear_coleccion(nombre_coleccion)
    random.seed(semilla)

    if estrategia == 'grafo':
        dimensiones = {}
        for e in espacios:
            altura = ZONA_ALTURA.get(int(e.get('zona') or 5), 2.8)
            dimensiones[e['clave']] = _dimensiones_espacio(e.get('area') or 0, altura)
        posiciones = _generar_posiciones_por_grafo(espacios, dimensiones, posiciones_diagrama)
    else:
        posiciones = _generar_posiciones_espacios(espacios, estrategia, semilla)

    objetos = []
    for e in espacios:
        pos = posiciones.get(e['clave'], (0.0, 0.0))
        obj = _crear_volumen_espacio(e, pos)

        # Mover a la colección destino
        for collection in obj.users_collection:
            collection.objects.unlink(obj)
        col.objects.link(obj)
        objetos.append(obj)

    return col, objetos


# ── Función principal ───────────────────────────────────────────────

def main():
    args = parse_args()

    lead_id = int(args.get('proyecto', 21))
    db_path = args.get('db', DEFAULT_DB)
    n_variaciones = int(args.get('variaciones', 3))
    semilla_base = int(args.get('semilla', int(time.time())))
    usar_supabase = 'supabase' in args

    posiciones_diagrama = None
    posiciones_path = args.get('posiciones')
    if posiciones_path and os.path.exists(posiciones_path):
        with open(posiciones_path, 'r', encoding='utf-8') as f:
            posiciones_diagrama = json.load(f)

    print(f"\n{'='*60}")
    print(f"  GENERADOR DE VOLUMETRÍA SOMA")
    print(f"{'='*60}")
    print(f"  Proyecto: {lead_id}")
    print(f"  Modo: {'Supabase' if usar_supabase else 'SQLite local'}")
    print(f"  Variaciones: {n_variaciones}")
    print(f"  Semilla: {semilla_base}")
    print(f"  Posiciones diagrama: {'Sí' if posiciones_diagrama else 'No'}")
    print(f"{'='*60}\n")

    # ── 1. Cargar datos ────────────────────────────────────────────

    if usar_supabase:
        supabase_url = args.get('supabase-url', os.environ.get('SUPABASE_URL', ''))
        supabase_key = args.get('supabase-key', os.environ.get('SUPABASE_KEY', ''))
        data = LeapData(supabase_url=supabase_url, supabase_key=supabase_key)
    else:
        data = LeapData(db_path=db_path)

    datos = data.leer_proyecto(lead_id)
    proyecto = datos['proyecto']
    espacios = datos['espacios']

    if not proyecto:
        print(f"❌ Proyecto {lead_id} no encontrado")
        return

    if not espacios:
        print(f"❌ Proyecto {lead_id} no tiene programa arquitectónico")
        return

    print(f"📂 Proyecto: {proyecto.get('nombre_proyecto', 'Sin nombre')}")
    print(f"   Tipo: {proyecto.get('tipo_proyecto', 'N/D')}")
    print(f"   m²: {proyecto.get('m2', 'N/D')}")
    print(f"   Espacios: {len(espacios)}")

    # ── 2. Normalizar espacios (dimensiones + relaciones) ───────────

    # Cada espacio llevará su nombre, zona, área y relaciones directas.
    area_total = sum(float(e.get('area') or 0) for e in espacios)
    print("\n📊 Programa")
    for e in espacios:
        nombre = (e.get('espacio') or e.get('clave') or 'Espacio').strip()
        zona = e.get('zona')
        relaciones = e.get('relaciones') or []
        print(f"   {e['clave']:3} [Z{zona}] {nombre:18} {float(e.get('area') or 0):6.1f} m²  → {relaciones}")
    print(f"\n   TOTAL PROGRAMA: {area_total:.1f} m²")

    # ── 3. Verificar contra restricciones ───────────────────────────

    if datos.get('restricciones'):
        verificacion = calcular_huella_con_restricciones(area_total, datos['restricciones'])
        if verificacion.get('cabe') is not None:
            if verificacion['cabe']:
                print(f"\n✅ PROGRAMA CABE en el terreno (diferencia: +{verificacion['diferencia_m2']:.1f}m²)")
            else:
                print(f"\n⚠️  PROGRAMA EXCEDE el terreno (faltan: {abs(verificacion['diferencia_m2']):.1f}m²)")
            print(f"   COS: {verificacion['cos_aplicado']}, Pisos máx: {verificacion['pisos_max']}")
    else:
        print(f"\n⚠️  Sin restricciones normativas definidas — modo abstracto")

    # ── 4. Generar volumetría en Blender ────────────────────────────

    if IN_BLENDER:
        print(f"\n🎨 Generando volumetría en Blender...")

        # Limpiar escena
        limpiar_escena()

        # Colección principal: respeta la posición del grafo de relaciones
        # (los centroides de los círculos del grafo son el punto de partida y
        # las cajas se acercan hasta tocarse formando una sola pieza).
        # Si no hay posiciones del diagrama, cae al empaquetado compacto.
        if posiciones_diagrama:
            generar_variacion('Diagrama', espacios, 'grafo', semilla_base, posiciones_diagrama)
            print(f"   ✅ Diagrama (empaquetado según posición del grafo)")
        else:
            generar_variacion('Base', espacios, 'compacto', semilla_base)
            print(f"   ✅ Base (compacto — componentes conexas, sin posiciones de grafo)")

        # ── 5. Guardar .blend ──────────────────────────────────────

        nombre_proyecto = proyecto.get('nombre_proyecto', f'proyecto_{lead_id}')
        nombre_limpio = nombre_proyecto.replace(' ', '_').replace('/', '_')
        output_dir = os.path.join(PROYECTO_DIR, 'scripts_automatizacion', 'blender', 'output')
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f'volumetria_{nombre_limpio}.blend')

        bpy.ops.wm.save_as_mainfile(filepath=output_path)

        print(f"\n{'='*60}")
        print(f"  ✅ GUARDADO: {output_path}")
        print(f"{'='*60}")
        print(f"  Colecciones: 1")
        print(f"  Objetos totales: {sum(len(col.objects) for col in bpy.data.collections if col.name.startswith(('Base', 'Diagrama')))}")
        print(f"{'='*60}\n")

    else:
        print(f"\n⚠️  Fuera de Blender — mostrando resumen de datos solamente")
        print(f"   Para generar el .blend, ejecuta:")
        print(f'   blender --background --python "{os.path.join(SCRIPT_DIR, "generar_volumetria.py")}" -- --proyecto {lead_id}')


# ── Entry point ─────────────────────────────────────────────────────

if __name__ == '__main__':
    main()
