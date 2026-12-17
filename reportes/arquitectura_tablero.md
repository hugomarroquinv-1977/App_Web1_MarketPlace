# Arquitectura del tablero analítico Olist

## 1. Estructura de carpetas y archivos de `tablero/`

```
tablero/
├── api/
│   └── index.py                 # Punto de entrada para Vercel (expone `app`)
├── app/
│   ├── __init__.py              # Crea la aplicación Flask (función create_app)
│   ├── models/
│   │   ├── db.py                # Conexión a Supabase (una conexión por petición, sslmode=require, cierra al terminar)
│   │   └── consultas.py         # Una función por pregunta de negocio (7 funciones + filtros)
│   ├── controllers/
│   │   └── routes.py            # Rutas de Flask: /, /api/filtros, /api/datos, /salud
│   ├── views/
│   │   └── templates/
│   │       └── index.html       # Página única del tablero (con filtros y 7 secciones de preguntas)
│   └── static/
│       ├── css/
│       │   └── style.css        # Estilos visuales del tablero
│       └── js/
│           └── app.js           # Interactividad: llama a /api/datos y pinta gráficos/indicadores
├── vercel.json                  # Configuración de Vercel
├── requirements.txt             # flask, psycopg2-binary, python-dotenv
└── iniciar_local.py             # Inicia el tablero en http://localhost:5000 con uv run
```

## 2. Responsabilidad de cada archivo

| Archivo | Tipo | Responsabilidad |
|---|---|---|
| `tablero/iniciar_local.py` | Entrada local | Crea la app con `create_app()` y la ejecuta en `http://localhost:5000`. Usado con `uv run`. |
| `tablero/app/__init__.py` | Modelo/Fábrica | Función `create_app()` que configura Flask, registra el blueprint de rutas y devuelve la app. |
| `tablero/app/models/db.py` | Modelo | Función `get_conexion()` que abre una conexión de solo lectura a Supabase con `sslmode=require` y la cierra tras cada petición. No imprime ni almacena `DATABASE_URL`. |
| `tablero/app/models/consultas.py` | Modelo | Una función por cada una de las 7 preguntas de negocio, más una para los filtros. Cada función recibe parámetros (anio, estado) y devuelve un diccionario listo para serializar a JSON. Solo sentencias SELECT con parámetros (`%s`). |
| `tablero/app/controllers/routes.py` | Controlador | Blueprint de Flask con 4 rutas: `GET /`, `GET /api/filtros`, `GET /api/datos`, `GET /salud`. Cada ruta llama a las funciones de consultas y devuelve JSON o renderiza la plantilla. |
| `tablero/app/views/templates/index.html` | Vista | Página única del tablero con los filtros (año, estado) y las 7 secciones de preguntas. Consume el JSON de `/api/datos` vía fetch. |
| `tablero/app/static/css/style.css` | Estático | Estilos visuales del tablero: diseño profesional, sobrio, en español, legible en portátil. |
| `tablero/app/static/js/app.js` | Estático | Lógica de frontend: obtener datos de `/api/datos`, aplicar filtros, pintar indicadores y gráficos (Chart.js o similar). |
| `tablero/api/index.py` | Entrada Vercel | Importa `create_app` de `tablero.app` y expone la variable `app` para Vercel serverless. |
| `tablero/vercel.json` | Configuración | Configuración de despliegue en Vercel. |
| `tablero/requirements.txt` | Dependencias | `flask`, `psycopg2-binary`, `python-dotenv`. Nunca `duckdb` ni `pandas`. |

## 3. Rutas de Flask

| Ruta | Método | Controlador | Datos entregados a la vista |
|---|---|---|---|
| `GET /` | GET | `routes.index` | Renderiza `index.html` con los datos iniciales (o vacíos para cargar por AJAX). |
| `GET /api/filtros` | GET | `routes.filtros` | JSON: `{ "anios": [...], "estados": [...] }` con los valores disponibles para los filtros. |
| `GET /api/datos` | GET | `routes.datos` | JSON único con todos los indicadores y respuestas a las 7 preguntas (ver contrato abajo). Recibe parámetros opcionales `anio` y `estado`. |
| `GET /salud` | GET | `routes.salud` | JSON: `{ "salud": "ok" }` si la conexión a Supabase funciona, o `{ "salud": "error" }` si falla. Nunca muestra la cadena de conexión. |

## 4. Contrato del JSON de `GET /api/datos`

Endpoint: `GET /api/datos?anio=<int|todos>&estado=<sigla|todos>`

Devuelve un objeto JSON con las siguientes llaves:

| Llave | Tipo | Descripción | Ejemplo |
|---|---|---|---|
| `indicadores` | objeto | Cifras globales del tablero | `{ "ventas": 13591643.70, "flete": 2256599.44, "pedidos": 112650, "ticket_promedio": 120.65, "clientes": 96096, "calificacion_promedio": 4.29, "porcentaje_entrega_tardia": 12.5 }` |
| `ventas_por_mes` | array | Ventas y pedidos agrupados por mes | `[ { "mes": "2017-01", "ventas": 450000.00, "pedidos": 3700 }, ... ]` |
| `categorias` | array | Top 10 categorías con ventas y porcentaje acumulado (Pareto) | `[ { "categoria": "health_beauty", "ventas": 1258681.34, "porcentaje_acumulado": 9.3 }, ... ]` |
| `estados` | array | Top 10 estados de clientes con cantidad de pedidos | `[ { "estado": "SP", "pedidos": 45000 }, ... ]` |
| `pagos` | array | Tipo de pago y porcentaje de pedidos | `[ { "tipo": "credit_card", "porcentaje_pedidos": 76.8 }, ... ]` |
| `entrega_por_mes` | array | Días promedio de entrega y % tardío por mes | `[ { "mes": "2017-01", "dias_promedio": 12.4, "porcentaje_tardio": 15.2 }, ... ]` |
| `satisfaccion` | objeto | Distribución de calificaciones 1-5 y promedio a tiempo vs tardía | `{ "distribucion": { "1": 1200, "2": 3400, "3": 8900, "4": 25000, "5": 74150 }, "promedio_a_tiempo": 4.45, "promedio_tardia": 2.30 }` |
| `vendedores` | array | Top 10 vendedores con ciudad, estado, ventas y pedidos | `[ { "id_vendedor": "abc123", "ciudad": "sao paulo", "estado": "SP", "ventas": 500000.00, "pedidos": 4500 }, ... ]` |

**Notas del contrato:**
- Los números se entregan como valores numéricos (float/int), sin formato de moneda. El formateo a R$ con punto para miles y coma para decimales se hace en el frontend (JavaScript).
- `indicadores.ventas` = suma de `precio` de `estrella.hechos_ventas`.
- `indicadores.flete` = suma de `flete` de `estrella.hechos_ventas` (mostrado aparte).
- `indicadores.pedidos` = COUNT(DISTINCT id_pedido) en `estrella.hechos_ventas`.
- `indicadores.ticket_promedio` = ventas / pedidos.
- `indicadores.clientes` = COUNT(DISTINCT id_cliente_unico) en `estrella.dim_cliente`.
- `indicadores.calificacion_promedio` = AVG(calificacion) en `estrella.dim_pedido` (solo pedidos con calificacion no nula).
- `indicadores.porcentaje_entrega_tardia` = pedidos con `entrega_tardia = TRUE` / total de pedidos con `dias_entrega` no nulo * 100.

## 5. Tabla y columnas del esquema estrella usadas por cada pregunta

| Pregunta | Tablas usadas | Columnas clave |
|---|---|---|
| 1. Ventas y evolución mensual | `hechos_ventas`, `dim_fecha` | `hechos_ventas.precio`, `hechos_ventas.id_pedido`, `dim_fecha.fecha`, `dim_fecha.anio`, `dim_fecha.mes` |
| 2. Pareto de categorías | `hechos_ventas`, `dim_producto` | `hechos_ventas.precio`, `hechos_ventas.id_producto`, `dim_producto.categoria`, `dim_producto.categoria_ingles` |
| 3. Estados de clientes | `hechos_ventas`, `dim_cliente` | `hechos_ventas.id_cliente`, `dim_cliente.id_cliente`, `dim_cliente.estado` |
| 4. Cómo pagan (por pedido) | `hechos_ventas`, `dim_pedido` | `hechos_ventas.id_pedido`, `dim_pedido.id_pedido`, `dim_pedido.tipo_pago_principal` |
| 5. ¿Entregamos a tiempo? (por pedido) | `hechos_ventas`, `dim_pedido` | `hechos_ventas.id_pedido`, `dim_pedido.id_pedido`, `dim_pedido.dias_entrega`, `dim_pedido.entrega_tardia`, `dim_pedido.fecha_compra` |
| 6. Satisfacción y entrega tardía (por pedido) | `hechos_ventas`, `dim_pedido` | `hechos_ventas.id_pedido`, `dim_pedido.id_pedido`, `dim_pedido.calificacion`, `dim_pedido.entrega_tardia`, `dim_pedido.dias_entrega` |
| 7. Vendedores que más venden | `hechos_ventas`, `dim_vendedor` | `hechos_ventas.precio`, `hechos_ventas.id_vendedor`, `dim_vendedor.id_vendedor`, `dim_vendedor.ciudad`, `dim_vendedor.estado` |

**Regla importante para preguntas 4, 5 y 6:** Se obtiene primero la lista de `id_pedido` distintos de `hechos_ventas` (aplicando filtros de año y estado del cliente), luego se hace JOIN con `dim_pedido` sobre `id_pedido`. Nunca se cuenta un pedido dos veces aunque tenga varios productos.

## 6. Filtros del tablero

- **Año de compra:** Todos, 2016, 2017, 2018. Se aplica sobre `dim_fecha.anio` (unido a `hechos_ventas` por `fecha_compra`).
- **Estado del cliente:** Todos y cada estado de Brasil. Se aplica sobre `dim_cliente.estado` (unido a `hechos_ventas` por `id_cliente`).
- Todos los indicadores y gráficos responden a ambos filtros simultáneamente.

## 7. Cómo funciona en local y en Vercel

### En local
1. El usuario ejecuta `uv run tablero/iniciar_local.py`.
2. `iniciar_local.py` importa `create_app` de `tablero.app` y crea la aplicación.
3. La app se ejecuta en `http://localhost:5000`.
4. Cada petición HTTP abre una conexión a Supabase con `sslmode=require`, ejecuta las consultas necesarias y cierra la conexión al terminar.
5. `DATABASE_URL` se lee del archivo `.env` en la raíz del proyecto con `python-dotenv`.

### En Vercel
1. El despliegue usa únicamente la carpeta `tablero/`.
2. `vercel.json` configura la función serverless.
3. `api/index.py` importa `create_app` desde `tablero.app` y expone la variable `app` como el handler de Vercel.
4. `requirements.txt` contiene solo `flask`, `psycopg2-binary` y `python-dotenv`.
5. `DATABASE_URL` se configura como variable de entorno en el panel de Vercel (no en el código).

## 8. Reglas de seguridad y rendimiento

- Solo consultas de lectura (`SELECT`) con parámetros (`%s`). Nunca se arma SQL concatenando texto de usuario.
- Una conexión por petición, abierta al inicio y cerrada al finalizar.
- `sslmode=require` obligatorio para todas las conexiones a Supabase.
- Nunca se muestran credenciales ni la cadena de conexión en el chat, reportes o código.
- Sin sentencias preparadas (usar parámetros estándar de psycopg2).
