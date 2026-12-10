"""
leap_utils.py — Capa de datos para el generador de volumetría SOMA.

Lee datos de programa arquitectónico y restricciones normativas desde:
  - SQLite local (web/EjemploBD/proyectos_arquitectonicos.db)
  - Supabase REST API (sin psycopg2, solo urllib + json)

Uso fuera de Blender:
  from leap_utils import LeapData
  data = LeapData(db_path="path/to/proyectos_arquitectonicos.db")
  proyecto = data.leer_proyecto(lead_id=21)

Uso dentro de Blender:
  sys.path.insert(0, '/ruta/a/scripts_automatizacion/blender')
  from leap_utils import LeapData
"""

import json
import math
import sqlite3
import urllib.request
import urllib.error
import os

# ── Colores SOMA (RGB 0-1 para Blender) ─────────────────────────────
ZONA_COLOR = {
    1: (0.30, 0.48, 0.90),   # Social — azul
    2: (0.90, 0.80, 0.20),   # Operativa — amarillo
    3: (0.90, 0.30, 0.30),   # Descanso — rojo
    4: (0.90, 0.50, 0.20),   # Soporte — naranja
    5: (0.60, 0.20, 0.80),   # Transición — morado
}

ZONA_NOMBRE = {
    1: "Social",
    2: "Operativa",
    3: "Descanso",
    4: "Soporte",
    5: "Transición",
}

# Alturas por zona (metros)
ZONA_ALTURA = {
    1: 3.0,    # Social — techos más altos
    2: 2.6,    # Operativa — estándar
    3: 3.0,    # Descanso — confort
    4: 2.6,    # Soporte — servicio
    5: 2.8,    # Transición — intermedio
}


class LeapData:
    """Capa de datos abstracta para leer programa + restricciones."""

    def __init__(self, db_path=None, supabase_url=None, supabase_key=None):
        """
        Args:
            db_path: Ruta al SQLite local.
            supabase_url: URL del proyecto Supabase (ej: https://xxx.supabase.co)
            supabase_key: Anon key de Supabase
        """
        self.db_path = db_path
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key

    def _is_remote(self):
        return self.supabase_url and self.supabase_key

    # ── Lectura de SQLite ──────────────────────────────────────────

    def _query_sqlite(self, query, params=()):
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(query, params)
            rows = [dict(r) for r in cur.fetchall()]
            conn.close()
            return rows
        except sqlite3.OperationalError:
            return []

    # ── Lectura de Supabase REST ───────────────────────────────────

    def _query_supabase(self, table, filters=None):
        """Consulta Supabase vía PostgREST (sin psycopg2)."""
        url = f"{self.supabase_url}/rest/v1/{table}"
        params = []
        if filters:
            for col, op, val in filters.items():
                if op == 'eq':
                    params.append(f"{col}=eq.{val}")
        if params:
            url += "?" + "&".join(params)

        req = urllib.request.Request(url)
        req.add_header("apikey", self.supabase_key)
        req.add_header("Authorization", f"Bearer {self.supabase_key}")
        req.add_header("Accept", "application/json")

        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    # ── API pública ────────────────────────────────────────────────

    def leer_proyecto(self, lead_id):
        """
        Lee los datos de un proyecto: captura_web + programa_arquitectonico.

        Returns:
            dict con claves: proyecto, espacios
        """
        if self._is_remote():
            return self._leer_remoto(lead_id)
        else:
            return self._leer_local(lead_id)

    def _leer_local(self, lead_id):
        # Datos del proyecto
        proyectos = self._query_sqlite(
            "SELECT id, nombre_proyecto, tipo_proyecto, m2 FROM captura_web WHERE id=?",
            (lead_id,)
        )
        proyecto = proyectos[0] if proyectos else None

        # Programa arquitectónico
        espacios = self._query_sqlite(
            "SELECT clave, espacio, area, zona, tipo, relacion_directa, usuarios "
            "FROM programa_arquitectonico WHERE lead_id=? ORDER BY zona, id",
            (lead_id,)
        )

        # Parsear relaciones JSON
        for e in espacios:
            rel = e.get('relacion_directa', '[]')
            if isinstance(rel, str):
                try:
                    e['relaciones'] = json.loads(rel)
                except (json.JSONDecodeError, TypeError):
                    e['relaciones'] = []
            else:
                e['relaciones'] = rel or []

        # Restricciones normativas
        restricciones = self._query_sqlite(
            "SELECT * FROM restricciones_normativas WHERE lead_id=?",
            (lead_id,)
        )
        restriccion = restricciones[0] if restricciones else None

        # Datos del sitio
        sitiodata = self._query_sqlite(
            "SELECT * FROM datos_sitio WHERE lead_id=?",
            (lead_id,)
        )
        sitio = sitiodata[0] if sitiodata else None

        return {
            'proyecto': proyecto,
            'espacios': espacios,
            'restricciones': restriccion,
            'sitio': sitio,
        }

    def _leer_remoto(self, lead_id):
        # Datos del proyecto
        proys = self._query_supabase('captura_web', {'id': 'eq', lead_id: lead_id})
        proyecto = proys[0] if proys else None

        # Programa
        espacios_raw = self._query_supabase('programa_arquitectonico', {'lead_id': 'eq', lead_id: lead_id})
        espacios = []
        for e in espacios_raw:
            rel = e.get('relacion_directa', '[]')
            if isinstance(rel, str):
                try:
                    e['relaciones'] = json.loads(rel)
                except (json.JSONDecodeError, TypeError):
                    e['relaciones'] = []
            else:
                e['relaciones'] = rel or []
            espacios.append(e)

        # Restricciones
        restricciones = self._query_supabase('restricciones_normativas', {'lead_id': 'eq', lead_id: lead_id})
        restriccion = restricciones[0] if restricciones else None

        # Sitio
        sitios = self._query_supabase('datos_sitio', {'lead_id': 'eq', lead_id: lead_id})
        sitio = sitios[0] if sitios else None

        return {
            'proyecto': proyecto,
            'espacios': espacios,
            'restricciones': restriccion,
            'sitio': sitio,
        }

    def leer_normativas(self, normativas_path=None):
        """Carga el JSON de COS/CUS del PMDU de Mérida."""
        if normativas_path is None:
            normativas_path = os.path.join(
                os.path.dirname(__file__), '..', '..', 'biblioteca', 'normativas', 'COS_CUS_MERIDA.json'
            )
            normativas_path = os.path.normpath(normativas_path)
        with open(normativas_path, 'r', encoding='utf-8') as f:
            return json.load(f)


# ── Funciones de procesamiento ──────────────────────────────────────

def agrupar_por_zona(espacios):
    """
    Agrupa espacios por zona SOMA.

    Returns:
        dict: {zona_num: {nombre, espacios, area_total, claves}}
    """
    zonas = {}
    for e in espacios:
        z = e.get('zona', 5)
        if z not in zonas:
            zonas[z] = {
                'nombre': ZONA_NOMBRE.get(z, f'Zona {z}'),
                'espacios': [],
                'area_total': 0,
                'claves': [],
            }
        zonas[z]['espacios'].append(e)
        zonas[z]['area_total'] += e.get('area', 0) or 0
        zonas[z]['claves'].append(e.get('clave', ''))
    return zonas


def calcular_dimensiones_zona(zona_num, area_total, seed=None):
    """
    Calcula dimensiones de un volumen rectangular para una zona.

    Args:
        zona_num: Número de zona (1-5)
        area_total: Área total de la zona en m²
        seed: Seed para variabilidad (None = aleatorio)

    Returns:
        dict: {largo, ancho, altura, volumen}
    """
    import random
    if seed is not None:
        random.seed(seed)

    altura = ZONA_ALTURA.get(zona_num, 2.8)

    if area_total <= 0:
        return {'largo': 0, 'ancho': 0, 'altura': 0, 'volumen': 0}

    # Factor de proporción aleatorio (0.6 a 1.4)
    ratio = random.uniform(0.6, 1.4)
    largo = math.sqrt(area_total * ratio)
    ancho = area_total / largo if largo > 0 else 0

    return {
        'largo': round(largo, 2),
        'ancho': round(ancho, 2),
        'altura': round(altura, 2),
        'volumen': round(area_total * altura, 2),
    }


def leer_relaciones_entre_zonas(espacios):
    """
    Mapea relaciones entre espacios a edges entre zonas.

    Returns:
        list de tuplas: [(zona_a, zona_b), ...]
    """
    edges = set()
    for e in espacios:
        zona_origen = e.get('zona')
        for rel_clave in e.get('relaciones', []):
            # Buscar la zona del espacio relacionado
            for e2 in espacios:
                if e2.get('clave') == rel_clave:
                    zona_destino = e2.get('zona')
                    if zona_origen and zona_destino and zona_origen != zona_destino:
                        edge = tuple(sorted([zona_origen, zona_destino]))
                        edges.add(edge)
                    break
    return list(edges)


def calcular_huella_con_restricciones(area_total, restricciones, normativas=None):
    """
    Verifica si el programa cabe en el terreno según COS/CUS.

    Args:
        area_total: Área total del programa en m²
        restricciones: dict con COS, altura_max, retiros, etc.
        normativas: dict del JSON COS_CUS_MERIDA.json

    Returns:
        dict: {cabe, huella_necesaria, cos_aplicado, pisos_necesarios, volumen_total}
    """
    if not restricciones:
        return {'cabe': None, 'nota': 'Sin restricciones definidas'}

    cos = restricciones.get('cos', 0.60)
    altura_max = restricciones.get('altura_max_m', 8.0)
    terreno_m2 = restricciones.get('superficie_terreno_m2')  # Puede venir del sitio

    if not terreno_m2:
        return {'cabe': None, 'nota': 'Sin superficie de terreno definida'}

    huella_max = terreno_m2 * cos
    pisos_max = int(altura_max / ZONA_ALTURA[3])  # Asumiendo piso estándar
    area_construible_max = huella_max * pisos_max

    return {
        'cabe': area_total <= area_construible_max,
        'huella_max_m2': round(huella_max, 2),
        'pisos_max': pisos_max,
        'area_construible_max_m2': round(area_construible_max, 2),
        'area_programa_m2': round(area_total, 2),
        'diferencia_m2': round(area_construible_max - area_total, 2),
        'cos_aplicado': cos,
        'altura_max_m': altura_max,
    }
