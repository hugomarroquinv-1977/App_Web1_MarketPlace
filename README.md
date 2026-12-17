# App_Web1_MarketPlace — Tablero analítico Olist

Tablero web analítico en Python (Flask, arquitectura MVC) que responde 7 preguntas de negocio del marketplace brasileño **Olist**. Lee siempre del modelo estrella publicado en **Supabase (PostgreSQL)**, tanto en local como en **Vercel**. Incluye además el pipeline reproducible que convierte los 8 CSV originales en el modelo estrella y en tablas resumen optimizadas.

> Proyecto académico — Universidad Fundepos · Técnico en IA Empresarial · Módulo IV.

---

## Tabla de contenido

- [Características principales](#características-principales)
- [Tecnologías](#tecnologías)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Requisitos previos](#requisitos-previos)
- [Configuración local](#configuración-local)
- [Pipeline de datos](#pipeline-de-datos)
- [Modelo estrella y tablas resumen](#modelo-estrella-y-tablas-resumen)
- [Preguntas de negocio y definiciones](#preguntas-de-negocio-y-definiciones)
- [Arquitectura de la aplicación](#arquitectura-de-la-aplicación)
- [Rutas de la API](#rutas-de-la-api)
- [Rendimiento](#rendimiento)
- [Seguridad y buenas prácticas](#seguridad-y-buenas-prácticas)
- [Despliegue en Vercel](#despliegue-en-vercel)
- [Informes del proyecto](#informes-del-proyecto)
- [Notas y limitaciones](#notas-y-limitaciones)

---

## Características principales

- **6 indicadores (KPIs):** ventas, pedidos, ticket promedio, clientes, calificación promedio y porcentaje de entregas tardías.
- **7 preguntas de negocio** resueltas con gráficos interactivos (Chart.js) y frases de lectura dinámicas.
- **Filtros:** año de la compra (Todos, 2016, 2017, 2018) y estado del cliente (Todos y cada estado de Brasil). Todos los indicadores y gráficos responden a los filtros.
- **Formato brasileño:** moneda en reales (`R$`), punto para miles y coma para decimales; interfaz en español.
- **Modelo estrella en Supabase:** 5 dimensiones + 1 tabla de hechos.
- **Tablas resumen** en Supabase para acelerar las consultas del tablero.
- **Optimización de velocidad:** una sola conexión por petición, caché en memoria de 10 minutos por combinación de filtros y registro de tiempos en consola.
- **Listo para Vercel:** punto de entrada serverless en `tablero/api/index.py` y configuración en `tablero/vercel.json`.

---

## Tecnologías

| Capa | Herramientas |
|---|---|
| Tablero (local y Vercel) | Python, Flask `3.1.3`, psycopg2-binary `2.9.13`, python-dotenv `1.2.4` |
| Base de datos del tablero | Supabase (PostgreSQL), esquema `estrella` |
| Frontend | HTML, CSS y JavaScript; Chart.js para los gráficos |
| Pipeline local | Python, uv, DuckDB (`olist.duckdb`), pandas |
| Despliegue | Vercel (funciones serverless de Python) + GitHub |

> El tablero publicado **no** usa DuckDB ni pandas; estas librerías solo existen en el pipeline local.

---

## Estructura del repositorio

```text
Proyecto_MarketPlace/
├── README.md
├── AGENTS.md                      # Contexto y reglas del proyecto
├── .gitignore                     # Ignora .env, .venv/, __pycache__/, olist.duckdb e Insumos/
├── pyproject.toml / uv.lock       # Dependencias locales gestionadas con uv
├── .python-version                # Versión de Python local (3.14)
├── iniciar_tablero.bat            # Inicia el tablero local y abre el navegador
├── pipeline/
│   ├── 01_perfilar.py             # Carga los CSV a la capa cruda e inventario de calidad
│   ├── 02_limpiar.py              # Crea la capa limpia
│   ├── 03_validar.py              # Valida reglas de negocio
│   ├── 04_modelar.py              # Construye el modelo estrella en DuckDB
│   ├── 05_publicar_supabase.py    # Publica el modelo estrella en Supabase
│   └── 06_resumenes_supabase.py   # Crea las tablas resumen del tablero en Supabase
├── reportes/                      # Informes en Markdown (en español)
│   ├── inventario.md
│   ├── bitacora.md
│   ├── reporte_validacion.md
│   ├── publicacion_supabase.md
│   ├── velocidad_tablero.md
│   ├── arquitectura_tablero.md
│   ├── arquitectura.md
│   └── plan_de_trabajo.md
├── tablero/                       # Aplicación Flask lista para Vercel
│   ├── api/
│   │   └── index.py               # Punto de entrada Vercel: expone app
│   ├── app/
│   │   ├── __init__.py            # Fábrica Flask create_app()
│   │   ├── models/
│   │   │   ├── db.py              # Conexión a Supabase (sslmode=require)
│   │   │   └── consultas.py       # Consultas de negocio, caché y una conexión por petición
│   │   ├── controllers/
│   │   │   └── routes.py          # Rutas Flask
│   │   ├── views/templates/
│   │   │   └── index.html         # Página del tablero
│   │   └── static/
│   │       ├── css/style.css
│   │       └── js/app.js
│   ├── vercel.json                # Rewrites hacia /api/index
│   ├── requirements.txt           # Solo flask, psycopg2-binary y python-dotenv
│   └── iniciar_local.py           # Servidor local en http://localhost:5000
├── src/                           # Paquete base del proyecto
└── .opencode/agents/              # Definiciones de subagentes de trabajo

# No versionados (ignorados por .gitignore):
#   .env              -> variable DATABASE_URL (secreto)
#   .venv/            -> entorno virtual local
#   olist.duckdb      -> base DuckDB local del pipeline
#   Insumos/          -> 8 CSV originales de Olist
```

---

## Requisitos previos

- **Python 3.14** (definido en `.python-version`) y **uv** instalado para ejecutar en local.
- Una cuenta y proyecto en **Supabase** con el esquema `estrella` publicado.
- Las 8 tablas CSV de Olist en la carpeta `Insumos/` (solo necesarias si se va a volver a ejecutar el pipeline local).
- Archivo `.env` en la raíz con la variable `DATABASE_URL` (nunca se sube al repositorio).

---

## Configuración local

1. Crear el archivo `.env` en la raíz del proyecto con la cadena de conexión de Supabase:

   ```env
   DATABASE_URL=postgresql://USUARIO:CONTRASENA@HOST:PUERTO/BASE_DATOS
   ```

   > `DATABASE_URL` es un secreto: no debe escribirse en el código, informes, chat ni commits. El código agrega `sslmode=require` al conectar.

2. Sincronizar dependencias (si es necesario):

   ```bash
   uv sync
   ```

3. Si el esquema `estrella` aún no está en Supabase, ejecutar el pipeline y publicarlo:

   ```bash
   uv run pipeline/01_perfilar.py
   uv run pipeline/02_limpiar.py
   uv run pipeline/03_validar.py
   uv run pipeline/04_modelar.py
   uv run pipeline/05_publicar_supabase.py
   uv run pipeline/06_resumenes_supabase.py
   ```

4. Iniciar el tablero local:

   ```bash
   uv run tablero/iniciar_local.py
   ```

   También se puede usar `iniciar_tablero.bat`, que ejecuta el servidor con `uv run` y abre el navegador en `http://localhost:5000`.

---

## Pipeline de datos

El pipeline transforma los 8 CSV de `Insumos/` en un modelo estrella confiable dentro de `olist.duckdb` (esquemas `crudo`, `limpio` y `estrella`) y luego lo publica en Supabase.

| Script | Qué hace |
|---|---|
| `pipeline/01_perfilar.py` | Carga los CSV en el esquema `crudo` y genera el inventario de calidad (`reportes/inventario.md`). |
| `pipeline/02_limpiar.py` | Crea el esquema `limpio` aplicando las decisiones de limpieza documentadas (`reportes/bitacora.md`). |
| `pipeline/03_validar.py` | Valida 8 reglas de negocio y escribe `reportes/reporte_validacion.md`. |
| `pipeline/04_modelar.py` | Construye el modelo estrella (`dim_cliente`, `dim_producto`, `dim_vendedor`, `dim_fecha`, `dim_pedido`, `hechos_ventas`). |
| `pipeline/05_publicar_supabase.py` | Publica las 6 tablas del esquema estrella en Supabase y compara conteos con DuckDB (`reportes/publicacion_supabase.md`). |
| `pipeline/06_resumenes_supabase.py` | Crea o recrea en Supabase las tablas resumen del tablero con sus índices. Es idempotente: puede volver a ejecutarse sin fallar. |

Todos los scripts se ejecutan con `uv run` desde la raíz del proyecto. Los datos de `Insumos/`, el archivo `.env` y `olist.duckdb` nunca se modifican ni se suben al repositorio.

---

## Modelo estrella y tablas resumen

Esquema `estrella` en Supabase (PostgreSQL):

| Tabla | Filas | Rol |
|---|---:|---|
| `dim_cliente` | 99,441 | Cliente por pedido, cliente único, ciudad y estado |
| `dim_producto` | 32,951 | Categoría, categoría en inglés y peso |
| `dim_vendedor` | 3,095 | Ciudad y estado del vendedor |
| `dim_fecha` | 774 | Año, mes, trimestre, día y día de la semana |
| `dim_pedido` | 99,441 | Estado, pago principal, calificación, días de entrega, entrega tardía |
| `hechos_ventas` | 112,650 | Precio, flete, total y claves de pedido, cliente, producto y vendedor |

Tablas resumen creadas por `pipeline/06_resumenes_supabase.py` (cada una con 2 índices):

| Tabla resumen | Filas | Uso principal |
|---|---:|---|
| `resumen_ventas_anio_estado` | 75 | Indicadores, top estados |
| `resumen_clientes_anio_estado` | 96,122 | Conteo de clientes únicos |
| `resumen_ventas_mes_estado` | 559 | Ventas y pedidos por mes |
| `resumen_categorias_anio_estado` | 2,542 | Pareto de categorías |
| `resumen_pagos_anio_estado` | 248 | Tipos de pago |
| `resumen_entrega_mes_estado` | 556 | Días promedio de entrega y % tardío por mes |
| `resumen_satisfaccion_anio_estado` | 563 | Distribución de calificaciones y promedio a tiempo vs. tardía |
| `resumen_vendedores_anio_estado` | 8,035 | Top vendedores (ciudad y estado) |

Todas las consultas del tablero leen de estas tablas resumen; para los filtros se consultan `dim_fecha` y `dim_cliente`. Ninguna consulta del tablero recorre `hechos_ventas` completa.

---

## Preguntas de negocio y definiciones

**Preguntas:**

1. ¿Cuánto vendemos y cómo evolucionan las ventas mes a mes?
2. ¿Qué categorías concentran las ventas? (Pareto)
3. ¿En qué estados de Brasil están nuestros clientes?
4. ¿Cómo pagan los clientes?
5. ¿Entregamos a tiempo?
6. ¿Qué tan satisfechos quedan los clientes y cuánto pesa una entrega tardía?
7. ¿Quiénes son los vendedores que más venden?

**Definiciones obligatorias:**

- **Ventas** = suma de `precio` de `estrella.hechos_ventas`. El flete se muestra aparte.
- **Pedidos** = cantidad de `id_pedido` distintos en `hechos_ventas`.
- **Ticket promedio** = ventas dividido entre pedidos.
- **Clientes** = cantidad de `id_cliente_unico` distintos.
- **Preguntas 4, 5 y 6** se calculan por pedido, no por producto: primero se obtiene la lista de pedidos distintos de `hechos_ventas` con los filtros aplicados y luego se une con `dim_pedido`. Nunca se cuenta un pedido dos veces.
- **Entrega tardía y días de entrega** se calculan solo sobre pedidos que tienen `dias_entrega`.
- **Moneda:** reales brasileños (`R$`), con punto para miles y coma para decimales.

---

## Arquitectura de la aplicación

Arquitectura MVC dentro de la carpeta `tablero/`:

| Archivo | Responsabilidad |
|---|---|
| `tablero/api/index.py` | Punto de entrada para Vercel: importa `create_app` y expone la variable `app`. |
| `tablero/app/__init__.py` | Fábrica `create_app()` que crea la app Flask, registra el blueprint y apunta a templates y static. |
| `tablero/app/models/db.py` | Abre la conexión a Supabase con `DATABASE_URL` y `sslmode=require`; se cierra siempre al terminar. |
| `tablero/app/models/consultas.py` | Funciones de negocio para indicadores y las 7 preguntas; conexión única por petición, caché de 10 minutos y registro de tiempos. |
| `tablero/app/controllers/routes.py` | Rutas Flask: `/`, `/api/filtros`, `/api/datos` y `/salud`. |
| `tablero/app/views/templates/index.html` | Página única del tablero con filtros, indicadores y las 7 secciones de preguntas. |
| `tablero/app/static/css/style.css` | Estilos visuales y diseño adaptable. |
| `tablero/app/static/js/app.js` | Lógica del frontend: carga filtros y datos, pinta indicadores y gráficos con Chart.js. |
| `tablero/iniciar_local.py` | Inicia el servidor local en `http://localhost:5000`. |
| `tablero/vercel.json` | Reescribe todas las rutas hacia `/api/index`. |
| `tablero/requirements.txt` | Dependencias exclusivas de Vercel: `flask`, `psycopg2-binary` y `python-dotenv`. |

---

## Rutas de la API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Página principal del tablero (HTML). |
| GET | `/api/filtros` | Lista de años y estados disponibles: `{ "anios": [...], "estados": [...] }`. |
| GET | `/api/datos?anio=<año>&estado=<sigla>` | Todos los indicadores y respuestas de las 7 preguntas en un solo JSON. Parámetros opcionales; `todos` u omitido = sin filtro. |
| GET | `/salud` | Comprueba la conexión a Supabase: `{ "salud": "ok" }`. Si falla devuelve error 500 sin exponer credenciales. |

**Claves del JSON de `/api/datos`:** `indicadores`, `ventas_por_mes`, `categorias`, `estados`, `pagos`, `entrega_por_mes`, `satisfaccion`, `vendedores`. Los valores numéricos se envían sin formato; el frontend aplica el formato brasileño.

---

## Rendimiento

El tablero fue optimizado sin cambiar cifras, rutas ni diseño:

- **Una sola conexión por petición** a Supabase (`sslmode=require`), compartida por todas las consultas de la página y cerrada en `finally`. Sin sentencias preparadas.
- **Tablas resumen** en Supabase en lugar de recorrer `hechos_ventas`.
- **Caché en memoria de 10 minutos** por combinación de filtros (año, estado) y también para las listas de años y estados. La segunda visita con los mismos filtros no consulta la base.
- **Registro de tiempos en consola** con el prefijo `[tiempo]`: conexión, cada consulta y página completa.

Mediciones locales principales (detalle en `reportes/velocidad_tablero.md`):

| Prueba | Antes | Después (1.ª visita) | Después (caché) |
|---|---:|---:|---:|
| Página completa sin filtros | 12.929 s | 1.313 s | ~0.03 s (cliente HTTP) |
| Página completa con filtro 2018 + SP | 6.495 s | 1.398 s | ~0.01 s (cliente HTTP) |

---

## Seguridad y buenas prácticas

- `DATABASE_URL` vive únicamente en `.env` en local y en las variables de entorno de Vercel. Nunca se imprime ni se versiona.
- Todas las consultas son `SELECT` con parámetros (`%s`); nunca se construye SQL pegando texto del usuario.
- Una conexión por petición, siempre con `sslmode=require`, cerrada al terminar.
- `.env`, `.venv/`, `__pycache__/`, `olist.duckdb` e `Insumos/` están en `.gitignore`.
- `tablero/requirements.txt` solo incluye `flask`, `psycopg2-binary` y `python-dotenv`; nunca `duckdb`, `pandas` ni otras librerías.
- No se usan sentencias preparadas.

---

## Despliegue en Vercel

El tablero está preparado para publicarse sola desde la carpeta `tablero/`:

1. Subir el repositorio a GitHub (`origin` ya está configurado en este proyecto).
2. En Vercel: **Add New → Project** e importar el repositorio de GitHub.
3. Configurar:
   - **Root Directory:** `tablero`
   - **Framework Preset:** Other
   - **Install Command / Build Command:** dejar los valores por defecto
4. Agregar la variable de entorno en Vercel:
   - `DATABASE_URL` = cadena de conexión de Supabase (definir la misma para Production, Preview y Development). No escribirla en el repositorio.
5. Hacer el deploy. Vercel usará:
   - `tablero/requirements.txt` para instalar `flask`, `psycopg2-binary` y `python-dotenv`.
   - `tablero/vercel.json` para redirigir todas las rutas a `/api/index`.
   - `tablero/api/index.py` como función serverless que expone `app`.
6. Verificar en la URL publicada:
   - `/` muestra el tablero con los indicadores y gráficos.
   - `/salud` responde `{ "salud": "ok" }`.
   - `/api/datos` y `/api/datos?anio=2018&estado=SP` devuelven datos.

**Importante:** la caché en memoria es por instancia de la función serverless; la primera visita de cada instancia es fría y las siguientes con los mismos filtros son instantáneas durante 10 minutos. Si se actualizan los datos del modelo estrella, volver a ejecutar `pipeline/06_resumenes_supabase.py` para refrescar las tablas resumen.

---

## Informes del proyecto

| Informe | Contenido |
|---|---|
| `reportes/inventario.md` | Inventario de calidad de los 8 CSV originales. |
| `reportes/bitacora.md` | Decisiones de limpieza y trazabilidad de cambios. |
| `reportes/reporte_validacion.md` | Resultado de las 8 reglas de validación (todas aprobadas). |
| `reportes/publicacion_supabase.md` | Comparativa de tablas y suma de precios publicadas en Supabase. |
| `reportes/velocidad_tablero.md` | Tiempos antes/después por consulta y verificación de cifras. |
| `reportes/arquitectura_tablero.md` | Arquitectura, rutas y contrato JSON del tablero. |
| `reportes/arquitectura.md` | Diseño de la aplicación del pipeline. |
| `reportes/plan_de_trabajo.md` | Plan y registro de entregas del proyecto. |

---

## Notas y limitaciones

- El tablero publicado **no lee `olist.duckdb` ni `Insumos/`**; lee únicamente Supabase.
- Para volver a ejecutar el pipeline local se necesita la carpeta `Insumos/` y `olist.duckdb`, que no están en GitHub por tamaño y confidencialidad del flujo de trabajo.
- Los filtros disponibles son año de compra y estado del cliente; los valores de años se obtienen de `dim_fecha` y los estados de `dim_cliente`.
- Las cifras verificadas del tablero incluyen: sin filtros Ventas `R$ 13.591.643,70`, Pedidos `98.666`, Ticket `R$ 137,75`; año 2018 Ventas `R$ 7.386.050,80`; año 2018 + SP Ventas `R$ 2.975.757,23`.
