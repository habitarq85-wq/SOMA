--
-- PostgreSQL database dump
--

\restrict 4ZMmGje03fbuQv3VUKuN232XIjOQqJCI85ciPywaKLkS1lFaRgbDUO4CYZErgaS

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: algoritmo_progreso; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.algoritmo_progreso (
    id integer NOT NULL,
    proyecto_id integer,
    seccion integer,
    paso text,
    estado text DEFAULT 'PENDIENTE'::text,
    updated_at text
);


ALTER TABLE public.algoritmo_progreso OWNER TO soma_user;

--
-- Name: algoritmo_progreso_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.algoritmo_progreso_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.algoritmo_progreso_id_seq OWNER TO soma_user;

--
-- Name: algoritmo_progreso_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.algoritmo_progreso_id_seq OWNED BY public.algoritmo_progreso.id;


--
-- Name: captura_web; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.captura_web (
    id integer NOT NULL,
    temp_id text,
    contacto text,
    respuestas_json text,
    analisis_procesado text,
    fecha text,
    estado text DEFAULT 'pendiente'::text,
    m2 real,
    honorarios_diseno real,
    inversion_obra_estimada real,
    nivel_proyecto text,
    pipeline_estado text DEFAULT 'lead'::text,
    estado_contacto text DEFAULT 'no programado'::text,
    nombre_proyecto text,
    tipo_proyecto text,
    nombre_cliente text,
    ubicacion text,
    m2_original real,
    nivel_original text,
    honorarios_original real,
    calle_numero text DEFAULT ''::text,
    colonia text DEFAULT ''::text,
    ciudad text DEFAULT ''::text,
    estado_ubic text DEFAULT ''::text
);


ALTER TABLE public.captura_web OWNER TO soma_user;

--
-- Name: captura_web_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.captura_web_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.captura_web_id_seq OWNER TO soma_user;

--
-- Name: captura_web_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.captura_web_id_seq OWNED BY public.captura_web.id;


--
-- Name: cobros; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.cobros (
    id integer NOT NULL,
    proyecto_id integer,
    concepto text,
    monto real,
    fecha_vencimiento text,
    fecha_pago text,
    estado text DEFAULT 'pendiente'::text,
    metodo_pago text,
    notas text
);


ALTER TABLE public.cobros OWNER TO soma_user;

--
-- Name: cobros_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.cobros_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cobros_id_seq OWNER TO soma_user;

--
-- Name: cobros_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.cobros_id_seq OWNED BY public.cobros.id;


--
-- Name: datos_sitio; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.datos_sitio (
    id integer NOT NULL,
    lead_id integer,
    superficie_terreno_m2 real,
    poligono_json text,
    orientacion_grados real,
    niveles_calle real,
    niveles_min real,
    niveles_max real,
    pendiente_pct real,
    tipo_suelo text,
    colindancias_json text,
    vialidad_tipo text,
    vialidad_ancho_m real,
    updated_at text
);


ALTER TABLE public.datos_sitio OWNER TO soma_user;

--
-- Name: datos_sitio_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.datos_sitio_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.datos_sitio_id_seq OWNER TO soma_user;

--
-- Name: datos_sitio_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.datos_sitio_id_seq OWNED BY public.datos_sitio.id;


--
-- Name: egresos; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.egresos (
    id integer NOT NULL,
    categoria text NOT NULL,
    concepto text NOT NULL,
    monto real NOT NULL,
    fecha date DEFAULT CURRENT_DATE NOT NULL,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.egresos OWNER TO soma_user;

--
-- Name: egresos_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.egresos_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.egresos_id_seq OWNER TO soma_user;

--
-- Name: egresos_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.egresos_id_seq OWNED BY public.egresos.id;


--
-- Name: fondos; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.fondos (
    id integer NOT NULL,
    nombre text,
    monto_mensual real DEFAULT 0,
    balance_actual real DEFAULT 0
);


ALTER TABLE public.fondos OWNER TO soma_user;

--
-- Name: fondos_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.fondos_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fondos_id_seq OWNER TO soma_user;

--
-- Name: fondos_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.fondos_id_seq OWNED BY public.fondos.id;


--
-- Name: matriz_inversion; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.matriz_inversion (
    id integer NOT NULL,
    proyecto_id integer,
    categoria text,
    prioridad_gasto integer,
    porcentaje_asignado real,
    monto_estimado real
);


ALTER TABLE public.matriz_inversion OWNER TO soma_user;

--
-- Name: matriz_inversion_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.matriz_inversion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.matriz_inversion_id_seq OWNER TO soma_user;

--
-- Name: matriz_inversion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.matriz_inversion_id_seq OWNED BY public.matriz_inversion.id;


--
-- Name: movimientos_fondo; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.movimientos_fondo (
    id integer NOT NULL,
    fondo_id integer,
    tipo text,
    monto real,
    fecha text,
    concepto text
);


ALTER TABLE public.movimientos_fondo OWNER TO soma_user;

--
-- Name: movimientos_fondo_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.movimientos_fondo_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.movimientos_fondo_id_seq OWNER TO soma_user;

--
-- Name: movimientos_fondo_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.movimientos_fondo_id_seq OWNED BY public.movimientos_fondo.id;


--
-- Name: programa_arquitectonico; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.programa_arquitectonico (
    id integer NOT NULL,
    lead_id integer,
    tipo text,
    espacio text,
    area real,
    zona integer,
    horario_inicio text,
    horario_fin text,
    mobiliario text,
    acontecimientos text,
    patrones_espaciales text,
    usuarios integer,
    clave text,
    relacion_directa text,
    instalaciones text
);


ALTER TABLE public.programa_arquitectonico OWNER TO soma_user;

--
-- Name: programa_arquitectonico_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.programa_arquitectonico_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.programa_arquitectonico_id_seq OWNER TO soma_user;

--
-- Name: programa_arquitectonico_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.programa_arquitectonico_id_seq OWNED BY public.programa_arquitectonico.id;


--
-- Name: restricciones_normativas; Type: TABLE; Schema: public; Owner: soma_user
--

CREATE TABLE public.restricciones_normativas (
    id integer NOT NULL,
    lead_id integer,
    zona_pmda text,
    cos real,
    cus real,
    area_permeable_min real,
    altura_max_m real,
    retiro_frontal_m real,
    retiro_lateral_m real,
    retiro_posterior_m real,
    cajones_estacionamiento integer,
    area_verde_min_pct real,
    fuente text,
    updated_at text
);


ALTER TABLE public.restricciones_normativas OWNER TO soma_user;

--
-- Name: restricciones_normativas_id_seq; Type: SEQUENCE; Schema: public; Owner: soma_user
--

CREATE SEQUENCE public.restricciones_normativas_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.restricciones_normativas_id_seq OWNER TO soma_user;

--
-- Name: restricciones_normativas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: soma_user
--

ALTER SEQUENCE public.restricciones_normativas_id_seq OWNED BY public.restricciones_normativas.id;


--
-- Name: algoritmo_progreso id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.algoritmo_progreso ALTER COLUMN id SET DEFAULT nextval('public.algoritmo_progreso_id_seq'::regclass);


--
-- Name: captura_web id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.captura_web ALTER COLUMN id SET DEFAULT nextval('public.captura_web_id_seq'::regclass);


--
-- Name: cobros id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.cobros ALTER COLUMN id SET DEFAULT nextval('public.cobros_id_seq'::regclass);


--
-- Name: datos_sitio id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.datos_sitio ALTER COLUMN id SET DEFAULT nextval('public.datos_sitio_id_seq'::regclass);


--
-- Name: egresos id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.egresos ALTER COLUMN id SET DEFAULT nextval('public.egresos_id_seq'::regclass);


--
-- Name: fondos id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.fondos ALTER COLUMN id SET DEFAULT nextval('public.fondos_id_seq'::regclass);


--
-- Name: matriz_inversion id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.matriz_inversion ALTER COLUMN id SET DEFAULT nextval('public.matriz_inversion_id_seq'::regclass);


--
-- Name: movimientos_fondo id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.movimientos_fondo ALTER COLUMN id SET DEFAULT nextval('public.movimientos_fondo_id_seq'::regclass);


--
-- Name: programa_arquitectonico id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.programa_arquitectonico ALTER COLUMN id SET DEFAULT nextval('public.programa_arquitectonico_id_seq'::regclass);


--
-- Name: restricciones_normativas id; Type: DEFAULT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.restricciones_normativas ALTER COLUMN id SET DEFAULT nextval('public.restricciones_normativas_id_seq'::regclass);


--
-- Data for Name: algoritmo_progreso; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.algoritmo_progreso (id, proyecto_id, seccion, paso, estado, updated_at) FROM stdin;
96	16	1	1.1	APROBADO	2026-06-25T10:57:54.425074
97	16	1	1.2	APROBADO	2026-06-25T11:37:05.873665
98	16	2	2.2.1.1	APROBADO	2026-06-25T11:54:59.148155
99	16	2	2.2.1.2	APROBADO	2026-06-25T12:15:45.880503
100	16	2	2.2.2.1	APROBADO	2026-06-25T12:15:48.882250
101	16	2	2.2.2.2	APROBADO	2026-06-25T12:15:51.096661
32	9	1	1.1	EN_PROGRESO	2026-06-22T11:50:06.848978
33	9	1	1.2	EN_PROGRESO	2026-06-22T11:50:07.754892
34	9	2	2.2.1.1	EN_PROGRESO	2026-06-22T11:50:21.001608
35	9	2	2.2.1.2	EN_PROGRESO	2026-06-22T11:50:21.883976
102	16	2	2.2.2.3	APROBADO	2026-06-25T12:15:53.693357
103	16	2	2.2.3	APROBADO	2026-06-25T12:15:57.353661
38	9	4	11	EN_PROGRESO	2026-06-22T11:53:20.308569
104	16	2	2.2.4.1	APROBADO	2026-06-25T12:16:00.045030
105	16	2	2.2.4.2	APROBADO	2026-06-25T12:16:02.355030
106	16	3	3.1	EN_PROGRESO	2026-06-26T11:26:17.561642
80	11	1	1.1	LISTO	\N
81	11	1	1.2	LISTO	\N
82	11	1	1.3	APROBADO	\N
83	11	2	2.1	LISTO	\N
84	11	2	2.2	LISTO	\N
85	11	2	2.3	LISTO	\N
86	11	3	3.1	EN_PROGRESO	\N
87	11	3	3.2	PENDIENTE	\N
88	11	3	3.3	PENDIENTE	\N
89	11	3	3.4	PENDIENTE	\N
90	11	3	3.5	PENDIENTE	\N
91	11	3	3.6	PENDIENTE	\N
92	11	3	3.7	NO_APLICA	\N
93	11	3	3.8	PENDIENTE	\N
94	11	3	3.9	PENDIENTE	\N
95	11	3	3.10	PENDIENTE	\N
\.


--
-- Data for Name: captura_web; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.captura_web (id, temp_id, contacto, respuestas_json, analisis_procesado, fecha, estado, m2, honorarios_diseno, inversion_obra_estimada, nivel_proyecto, pipeline_estado, estado_contacto, nombre_proyecto, tipo_proyecto, nombre_cliente, ubicacion, m2_original, nivel_original, honorarios_original, calle_numero, colonia, ciudad, estado_ubic) FROM stdin;
16	SOMA-24062026-1146	Anónimo	{"step1": "A", "step2": "B", "step3": "A", "step4": "A", "step5": "B", "step6": "A", "step7": "A", "step8": "B", "step9": "A", "step10": "A"}	========== REPORTE TÉCNICO DE INMERSIÓN ==========\nID: SOMA-24062026-1146\nCliente: María Fernanda López\nFecha: 24/06/2026 11:46\n\n--- ANÁLISIS MULTIDIMENSIONAL ---\n\n▶ FACHADA ABIERTA (Extroversión Urbana)\n   Psicología Ambiental: Fomento de la 'Vigilancia Natural' (Jane Jacobs) que reduce la ansiedad social. Aplica la Teoría de la Prospección y el Refugio (Appleton), donde el habitante domina visualmente el exterior sin sentirse vulnerable.\n   Lenguaje de Patrones: Implementación del Patrón 127 (Gradación de Intimidad) y Patrón 165 (Umbral). El acceso no es un punto, sino una secuencia de transición luz-sombra.\n   Space Syntax: Alta integración visual con el sistema de calles. Incrementa la inteligibilidad del nodo de acceso y la conectividad del 'VGA' (Visibility Graph Analysis) con el espacio público.\n   Conducta Ambiental: Territorialidad blanda: el usuario marca su dominio mediante filtros sutiles (cambios de nivel, vegetación) en lugar de barreras físicas, promoviendo conductas de civilidad urbana.\n   POE: Los usuarios reportan mayor satisfacción térmica por ventilación cruzada y una percepción de 'amplitud psicológica' que trasciende los metros cuadrados construidos.\n\n▶ RECIBIDOR VELADO (Gradación de Intimidad)\n   Psicología Ambiental: Teoría del Refugio y la Prospección (Appleton): el recibidor actúa como refugio que protege la intimidad del hogar mientras ofrece vistas parciales que insinúan el resto. Genera misterio y anticipación.\n   Lenguaje de Patrones: Patrón 127 (Gradación de Intimidad): secuencia de espacios que revelan gradualmente el programa. Patrón 129 (Espacio común en el centro) pospuesto tras un filtro visual.\n   Space Syntax: Estructura de alta profundidad: el recorrido desde el umbral hasta el núcleo social pasa por al menos un espacio de transición que segmenta la isovista.\n   Conducta Ambiental: Conducta de descubrimiento. El visitante no ve todo de inmediato, lo que genera curiosidad y una experiencia espacial más rica. El habitante controla qué se muestra y qué se reserva.\n   POE: Percepción de profundidad y ceremonial en el acceso. Los usuarios reportan que la casa 'se guarda algo' y que el recibidor funciona como filtro social y acústico.\n\n▶ ESPACIOS INTEGRADOS (Fluidez Adaptativa)\n   Psicología Ambiental: Sensación de libertad y control total del horizonte interno. Reduce la 'Fatiga de Confinamiento' mediante la percepción de un volumen continuo.\n   Lenguaje de Patrones: Patrón 129 (Espacio común en el centro) combinado con el Patrón 159 (Luz por dos lados). El espacio se lee como una unidad multifuncional.\n   Space Syntax: Máxima integración visual. El mapa de convexidad muestra un único espacio dominante que centraliza todas las actividades sociales.\n   Conducta Ambiental: Fomento de la vida social y encuentros aleatorios. La falta de barreras físicas diluye las jerarquías tradicionales del hogar.\n   POE: Valorado por la flexibilidad para eventos sociales. Crítica recurrente: falta de control de olores de cocina y ruido de áreas operativas.\n\n▶ MUCHA LUZ NATURAL (Activación Circadiana)\n   Psicología Ambiental: Sincronización del ritmo circadiano y mejora del estado de ánimo. La luz natural actúa como un antidepresivo biológico y regulador de serotonina.\n   Lenguaje de Patrones: Patrón 161 (Conexión con el paisaje) y Patrón 159 (Luz por dos lados). La luz es el material de construcción principal.\n   Space Syntax: La luz jerarquiza los nodos de mayor integración. Los espacios más iluminados se convierten naturalmente en los centros de actividad.\n   Conducta Ambiental: Incremento de la productividad matutina. El usuario tiende a habitar las zonas soleadas según la hora del día (Helitropismo).\n   POE: Impacto positivo en el ahorro energético. Riesgo: deslumbramiento en pantallas y fatiga visual si no se diseña protección solar adecuada.\n\n▶ LISOS Y SOBRIOS (Abstracción Geométrica)\n   Psicología Ambiental: Reducción del ruido visual (clutter). La sobriedad formal facilita la concentración y proyecta una imagen de modernidad y eficiencia.\n   Lenguaje de Patrones: Enfoque en el Patrón 210 (Paredes que comunican) mediante la pureza del color y la junta perfecta. Menos es más (Mies).\n   Space Syntax: Énfasis en la geometría pura del espacio. La ausencia de ornamento permite que la 'isovista' se concentre en la proporción y la luz.\n   Conducta Ambiental: Conducta de orden y pulcritud. El espacio actúa como un lienzo en blanco para que la personalidad del habitante destaque por sí sola.\n   POE: Percepción de 'higiene' y 'precisión'. Crítica: cualquier defecto constructivo es extremadamente visible; requiere un mantenimiento riguroso.\n\n▶ UN NIVEL (Horizontalidad Democrática)\n   Psicología Ambiental: Eliminación de barreras jerárquicas y físicas. Fomenta la equidad espacial y reduce la ansiedad por accesibilidad (diseño universal).\n   Lenguaje de Patrones: Patrón 104 (Jardín nivelado) y Patrón 167 (Conexión de planta baja). Integración total con el plano del suelo.\n   Space Syntax: Alta integración horizontal. Los recorridos son predecibles y directos, facilitando la navegación cognitiva (Wayfinding).\n   Conducta Ambiental: Interacción constante entre áreas. No hay 'segregación vertical', lo que mantiene a la familia en un mismo plano comunicativo.\n   POE: Máxima puntuación en comodidad para personas mayores o niños. Reto: requiere terrenos más grandes y mayor inversión en cimentación/techumbres.\n\n▶ JARDÍN VERDE (Biofilia Total)\n   Psicología Ambiental: Teoría de la Restauración (Kaplan). El contacto visual con plantas reduce niveles de cortisol y mejora el rendimiento cognitivo.\n   Lenguaje de Patrones: Patrón 171 (Árboles frutales) y Patrón 174 (Enrejado de madera). El edificio se funde con el ecosistema vivo.\n   Space Syntax: El jardín actúa como un 'espacio de transición' que suaviza el límite entre lo público y privado, mejorando la isovista exterior.\n   Conducta Ambiental: Conductas de cuidado y recreación. El usuario utiliza el exterior para actividades físicas o cultivo personal.\n   POE: Mejora dramática en el microclima (humedad y frescura). Reto: demanda alto mantenimiento y control de insectos/fauna local.\n\n▶ ACOGEDORES E ÍNTIMOS (Escala Humana)\n   Psicología Ambiental: Fomento de la 'Seguridad Ontológica' y el confort emocional. Las proporciones bajas inducen sentimientos de protección y calma.\n   Lenguaje de Patrones: Patrón 181 (Altura variable del techo) y Patrón 203 (Rincón de lectura). El espacio 'abraza' al usuario.\n   Space Syntax: Estructura de espacios acogedores que invitan a la permanencia. Las isovistas son cortas pero ricas en detalle.\n   Conducta Ambiental: Conductas de relajación, lectura y conversación íntima. El usuario se siente seguro y 'en su sitio'.\n   POE: Excelente confort térmico y acústico. Valoración máxima en recámaras y estudios. Riesgo: puede sentirse 'apretado' si no hay ventanas grandes.\n\n▶ VIDA SOCIAL ACTIVA (Plaza Doméstica)\n   Psicología Ambiental: La casa como nodo de intercambio y capital social. El habitante deriva satisfacción de su rol de anfitrión y conector de redes.\n   Lenguaje de Patrones: Patrón 125 (Entrada principal clara) y Patrón 130 (Áreas sociales al frente). La casa está lista para recibir.\n   Space Syntax: Alta conectividad entre el vestíbulo, la sala y la terraza. El diseño facilita el flujo de personas sin invadir la zona íntima.\n   Conducta Ambiental: Conductas extrovertidas. El mobiliario y los espacios se diseñan para la celebración y el encuentro colectivo.\n   POE: Valorado por la capacidad de albergar eventos. Crítica: requiere una zonificación muy estricta para no desgastar la privacidad familiar.\n\n▶ COLORES NEUTRALES (Silencio Cromático)\n   Psicología Ambiental: Reducción de la fatiga visual. Los tonos neutros facilitan la calma y permiten que el cerebro se enfoque en la luz y la forma.\n   Lenguaje de Patrones: Patrón 249 (Colores naturales) y Patrón 236 (Luz suave). El color no compite con la arquitectura, la acompaña.\n   Space Syntax: La neutralidad unifica los espacios, haciendo que la casa se perciba como un volumen único y coherente.\n   Conducta Ambiental: Conducta de adaptabilidad: el usuario puede cambiar el mobiliario sin romper la armonía. Es un lienzo para la vida cotidiana.\n   POE: Valoración de 'atemporalidad' y limpieza. Crítica: puede percibirse como 'frío' si no se compensa con texturas cálidas (madera/telas).\n\n--- VIABILIDAD ECONÓMICA (Nivel: INTEGRAL) ---\nEscala Estimada: 120.00 m²\nHonorarios Diseño SOMA: $42,000.00\nInversión de Obra (Paramétrica): $2,220,000.00 - $2,760,000.00\n\n*Nota: Costos paramétricos regionales para Yucatán.\n	2026-06-24T11:46:23.496047	pendiente	48	12000	2.22e+06	esencial	lead	no programado	Casa Perez	Vivienda unifamiliar	Juan Perez	{"calle_numero": "Calle 24 #345", "colonia": "Centro", "ciudad": "M\\u00e9rida", "estado": "Yucat\\u00e1n"}	120	integral	42000	Calle 24 #345	Centro	Mérida	Yucatán
17	SOMA-20260626-DEMO2	maria@ejemplo.com	{"step1":"B","step2":"A","step3":"A","step4":"A","step5":"B","step6":"A","step7":"B","step8":"A","step9":"A","step10":"B"}	\N	2026-06-26T16:00:00	pendiente	85	29750	1.275e+06	integral	contratado	contactado	Casa Los Lagos	Vivienda unifamiliar	María González	\N	\N	\N	\N	Calle 42 #320	Montebello	Mérida	Yucatán
\.


--
-- Data for Name: cobros; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.cobros (id, proyecto_id, concepto, monto, fecha_vencimiento, fecha_pago, estado, metodo_pago, notas) FROM stdin;
\.


--
-- Data for Name: datos_sitio; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.datos_sitio (id, lead_id, superficie_terreno_m2, poligono_json, orientacion_grados, niveles_calle, niveles_min, niveles_max, pendiente_pct, tipo_suelo, colindancias_json, vialidad_tipo, vialidad_ancho_m, updated_at) FROM stdin;
\.


--
-- Data for Name: egresos; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.egresos (id, categoria, concepto, monto, fecha, created_at) FROM stdin;
5	Luz	pago del recibo	920	2026-06-19	2026-06-19 09:53:13.77646
10	Internet	pago del mes	500	2026-06-15	2026-06-23 18:27:00.110375
11	Teléfono	pago del mes	200	2026-06-15	2026-06-23 18:27:22.805929
12	Suscripciones	suscripción gemini	100	2026-06-15	2026-06-23 18:27:51.605649
13	Salario	Juan Piña	15000	2026-06-15	2026-06-23 18:29:18.560314
\.


--
-- Data for Name: fondos; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.fondos (id, nombre, monto_mensual, balance_actual) FROM stdin;
4	LAPTOP DE RENDERS	500	500
5	LAPTOP ADMINISTRATIVA	340	340
\.


--
-- Data for Name: matriz_inversion; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.matriz_inversion (id, proyecto_id, categoria, prioridad_gasto, porcentaje_asignado, monto_estimado) FROM stdin;
13	16	Alcance Construcción (Promedio)	5	0.9834123	2.49e+06
14	16	Diseño SOMA (Integral)	5	0.016587678	42000
\.


--
-- Data for Name: movimientos_fondo; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.movimientos_fondo (id, fondo_id, tipo, monto, fecha, concepto) FROM stdin;
3	2	apartado	3000	2026-06-19T10:08:32.264451	Junio
4	4	apartado	500	2026-06-23T18:43:56.478792	Aportación mensual
5	5	apartado	340	2026-06-23T18:44:37.828207	Aportación mensual
\.


--
-- Data for Name: programa_arquitectonico; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.programa_arquitectonico (id, lead_id, tipo, espacio, area, zona, horario_inicio, horario_fin, mobiliario, acontecimientos, patrones_espaciales, usuarios, clave, relacion_directa, instalaciones) FROM stdin;
83	16	Deseado	Sala	16	1			[]	[]	[]	4	3	["1"]	
81	16	Deseado	Recámara	16	3			["Cama", "bur\\u00f3s", "cl\\u00f3set"]	[]	[]	2	1	["3", "2"]	Clima, datos, TV
84	17	Deseado	Sala	22	1	\N	\N	["Sillón", "Mesa centro", "Lámpara"]	\N	\N	6	1	["2","3"]	Clima, audio
85	17	Deseado	Comedor	16	1	\N	\N	["Mesa 8 pzas", "Sillas", "Aparador"]	\N	\N	8	2	["1","3"]	Clima, datos
86	17	Deseado	Cocina	14	1	\N	\N	["Estufa", "Refrigerador", "Campana", "Barra"]	\N	\N	3	3	["2"]	Hidráulica, gas, eléctrica
87	17	Deseado	Recámara principal	20	3	\N	\N	["Cama King", "Burós", "Clóset", "TV"]	\N	\N	2	4	["5"]	Clima, datos, TV
88	17	Deseado	Recámara secundaria	14	3	\N	\N	["Cama Queen", "Buró", "Clóset"]	\N	\N	2	5	["4"]	Clima
89	17	Deseado	Estudio	12	4	\N	\N	["Escritorio", "Silla", "Librero"]	\N	\N	1	6	["1"]	Datos, clima
90	17	Deseado	Baño completo	6	4	\N	\N	["WC", "Lavabo", "Regadera", "Mueble"]	\N	\N	2	7	["4","5"]	Hidráulica, sanitaria
91	17	Deseado	Baño visita	3	1	\N	\N	["WC", "Lavabo"]	\N	\N	2	8	["1","2"]	Hidráulica, sanitaria
92	17	Complementario	Cuarto de lavado	6	5	\N	\N	["Lavadora", "Secadora", "Tarja"]	\N	\N	1	9	["3"]	Hidráulica, sanitaria, gas
93	17	Complementario	Cochera	30	5	\N	\N	[]	\N	\N	2	10	[]	Eléctrica
94	17	Deseado	Terraza	25	2	\N	\N	["Mesa", "Sillas", "Asador"]	\N	\N	8	11	["1","2"]	Hidráulica, gas
82	16	Deseado	Comedor	16	1			["Mesa", "Silla"]	[]	[]	8	2	["1"]	clima, datos
\.


--
-- Data for Name: restricciones_normativas; Type: TABLE DATA; Schema: public; Owner: soma_user
--

COPY public.restricciones_normativas (id, lead_id, zona_pmda, cos, cus, area_permeable_min, altura_max_m, retiro_frontal_m, retiro_lateral_m, retiro_posterior_m, cajones_estacionamiento, area_verde_min_pct, fuente, updated_at) FROM stdin;
\.


--
-- Name: algoritmo_progreso_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.algoritmo_progreso_id_seq', 106, true);


--
-- Name: captura_web_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.captura_web_id_seq', 24, true);


--
-- Name: cobros_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.cobros_id_seq', 99, true);


--
-- Name: datos_sitio_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.datos_sitio_id_seq', 1, false);


--
-- Name: egresos_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.egresos_id_seq', 13, true);


--
-- Name: fondos_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.fondos_id_seq', 5, true);


--
-- Name: matriz_inversion_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.matriz_inversion_id_seq', 28, true);


--
-- Name: movimientos_fondo_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.movimientos_fondo_id_seq', 5, true);


--
-- Name: programa_arquitectonico_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.programa_arquitectonico_id_seq', 94, true);


--
-- Name: restricciones_normativas_id_seq; Type: SEQUENCE SET; Schema: public; Owner: soma_user
--

SELECT pg_catalog.setval('public.restricciones_normativas_id_seq', 1, false);


--
-- Name: algoritmo_progreso algoritmo_progreso_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.algoritmo_progreso
    ADD CONSTRAINT algoritmo_progreso_pkey PRIMARY KEY (id);


--
-- Name: captura_web captura_web_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.captura_web
    ADD CONSTRAINT captura_web_pkey PRIMARY KEY (id);


--
-- Name: cobros cobros_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.cobros
    ADD CONSTRAINT cobros_pkey PRIMARY KEY (id);


--
-- Name: datos_sitio datos_sitio_lead_id_key; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.datos_sitio
    ADD CONSTRAINT datos_sitio_lead_id_key UNIQUE (lead_id);


--
-- Name: datos_sitio datos_sitio_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.datos_sitio
    ADD CONSTRAINT datos_sitio_pkey PRIMARY KEY (id);


--
-- Name: egresos egresos_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.egresos
    ADD CONSTRAINT egresos_pkey PRIMARY KEY (id);


--
-- Name: fondos fondos_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.fondos
    ADD CONSTRAINT fondos_pkey PRIMARY KEY (id);


--
-- Name: matriz_inversion matriz_inversion_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.matriz_inversion
    ADD CONSTRAINT matriz_inversion_pkey PRIMARY KEY (id);


--
-- Name: movimientos_fondo movimientos_fondo_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.movimientos_fondo
    ADD CONSTRAINT movimientos_fondo_pkey PRIMARY KEY (id);


--
-- Name: programa_arquitectonico programa_arquitectonico_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.programa_arquitectonico
    ADD CONSTRAINT programa_arquitectonico_pkey PRIMARY KEY (id);


--
-- Name: restricciones_normativas restricciones_normativas_lead_id_key; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.restricciones_normativas
    ADD CONSTRAINT restricciones_normativas_lead_id_key UNIQUE (lead_id);


--
-- Name: restricciones_normativas restricciones_normativas_pkey; Type: CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.restricciones_normativas
    ADD CONSTRAINT restricciones_normativas_pkey PRIMARY KEY (id);


--
-- Name: cobros cobros_proyecto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.cobros
    ADD CONSTRAINT cobros_proyecto_id_fkey FOREIGN KEY (proyecto_id) REFERENCES public.captura_web(id);


--
-- Name: matriz_inversion matriz_inversion_proyecto_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.matriz_inversion
    ADD CONSTRAINT matriz_inversion_proyecto_id_fkey FOREIGN KEY (proyecto_id) REFERENCES public.captura_web(id);


--
-- Name: programa_arquitectonico programa_arquitectonico_lead_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: soma_user
--

ALTER TABLE ONLY public.programa_arquitectonico
    ADD CONSTRAINT programa_arquitectonico_lead_id_fkey FOREIGN KEY (lead_id) REFERENCES public.captura_web(id);


--
-- PostgreSQL database dump complete
--

\unrestrict 4ZMmGje03fbuQv3VUKuN232XIjOQqJCI85ciPywaKLkS1lFaRgbDUO4CYZErgaS

