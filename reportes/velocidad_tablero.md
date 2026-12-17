# Velocidad del tablero analítico Olist

Fecha de medición: 16/12/2026
Entorno: tablero local en `http://127.0.0.1:5000` leyendo del esquema `estrella` de Supabase (PostgreSQL) con `sslmode=require`.

## 1. Método de medición

- Cada consulta se cronometró en el servidor con `time.perf_counter()` y se registró en consola con el prefijo `[tiempo]`.
- La "página completa" es el tiempo total de la petición `GET /api/datos` (desde que entra la solicitud hasta que se arma la respuesta con las 8 consultas). También se midió el tiempo de cliente con una petición HTTP local.
- Pruebas realizadas:
  1. **Sin filtros:** carga de la página principal y `GET /api/datos` (año=todos, estado=todos).
  2. **Filtro 2018 + SP:** `GET /api/datos?anio=2018&estado=SP`.
- Para la medición "después" se reinició el servidor para que la caché estuviera vacía (primera visita). La segunda visita con los mismos filtros se reporta aparte como "caché".

## 2. Antes de optimizar

Cada consulta abría y cerraba su propia conexión a Supabase y leía sobre `estrella.hechos_ventas` completa.

### 2.1 Prueba 1: sin filtros (año=todos, estado=todos)

| Consulta | Tiempo (s) |
|---|---:|
| indicadores | 4.299 |
| ventas_por_mes | 1.197 |
| categorias | 0.932 |
| estados | 1.230 |
| pagos | 1.310 |
| entrega_por_mes | 0.924 |
| satisfaccion | 1.699 |
| vendedores | 1.336 |
| **Página completa `/api/datos` (servidor)** | **12.929** |
| Página completa `/api/datos` (cliente HTTP) | 12.935 |
| `/api/filtros` (servidor / cliente) | 1.476 / 1.480 |

### 2.2 Prueba 2: filtro año 2018 y estado SP (`anio=2018&estado=SP`)

| Consulta | Tiempo (s) |
|---|---:|
| indicadores | 1.140 |
| ventas_por_mes | 0.663 |
| categorias | 0.581 |
| estados | 0.694 |
| pagos | 0.867 |
| entrega_por_mes | 0.817 |
| satisfaccion | 1.001 |
| vendedores | 0.730 |
| **Página completa `/api/datos` (servidor)** | **6.495** |
| Página completa `/api/datos` (cliente HTTP) | 6.498 |

## 3. Cambios realizados

### 3.1 Una sola conexión por petición

- `tablero/app/models/consultas.py`: nueva función `obtener_datos(anio, estado)` que abre **una sola conexión** a Supabase con `sslmode=require`, la comparte con todas las consultas de la página y la cierra en un bloque `finally`.
- `filtros_disponibles()` también usa una sola conexión para las dos consultas de filtros.
- Se mantienen solo consultas `SELECT` con parámetros (`%s`), sin sentencias preparadas.

### 3.2 Tablas resumen en Supabase (`pipeline/06_resumenes_supabase.py`)

El script se ejecutó con `uv run pipeline/06_resumenes_supabase.py` y crea (eliminando y recreando, por lo que se puede volver a ejecutar sin fallar) en el esquema `estrella`:

| Tabla resumen | Filas | Índices |
|---|---:|---|
| `resumen_ventas_anio_estado` | 75 | (anio, estado_cliente), (estado_cliente, anio) |
| `resumen_clientes_anio_estado` | 96,122 | (anio, estado_cliente), (estado_cliente, anio) |
| `resumen_ventas_mes_estado` | 559 | (anio, estado_cliente), (estado_cliente, anio) |
| `resumen_categorias_anio_estado` | 2,542 | (anio, estado_cliente, categoria_ingles), (estado_cliente, anio) |
| `resumen_pagos_anio_estado` | 248 | (anio, estado_cliente, tipo_pago_principal), (estado_cliente, anio) |
| `resumen_entrega_mes_estado` | 556 | (anio, estado_cliente), (estado_cliente, anio) |
| `resumen_satisfaccion_anio_estado` | 563 | (anio, estado_cliente, calificacion), (estado_cliente, anio) |
| `resumen_vendedores_anio_estado` | 8,035 | (anio, estado_cliente, vendedor_ciudad, vendedor_estado), (estado_cliente, anio) |

**Sobre los indicadores que cuentan pedidos distintos:** ninguna consulta quedó sobre `hechos_ventas`. Los conteos distintos se conservan exactos porque cada pedido pertenece a un único año y a un único estado del cliente; por eso `COUNT(DISTINCT id_pedido)` se puede sumar entre grupos (año, estado) sin duplicar. Lo mismo aplica a pagos, satisfacción (un pedido tiene una sola calificación y un solo tipo de pago) y vendedores. El indicador `clientes` (que cuenta `id_cliente_unico` distintos, los cuales sí pueden repetirse entre años) usa `resumen_clientes_anio_estado` con grano (año, estado, id_cliente_unico) y hace `COUNT(DISTINCT id_cliente_unico)` sobre esa tabla resumen.

### 3.3 Caché en memoria de 10 minutos

- En `tablero/app/models/consultas.py`: caché por combinación normalizada de filtros `(año, estado)` con vencimiento de 600 segundos. Si la visita repite los mismos filtros antes de 10 minutos, se devuelve el resultado sin abrir conexión ni consultar la base.
- Las listas de filtros (`anios`, `estados`) se guardan igual durante 10 minutos.
- El registro en consola indica `caché` cuando la respuesta se sirve desde memoria.

### 3.4 Registro de tiempos en consola

Cada petición escribe en consola:
- `[tiempo] conexión Supabase: ... s`
- `[tiempo] consulta <nombre>: ... s` para cada una de las 8 consultas
- `[tiempo] petición /api/datos (...) página completa: ... s`
- `[tiempo] petición /api/filtros página completa: ... s` (o `caché`)

## 4. Comprobación de cifras

Se compararon las respuestas JSON completas antes y después (todas las llaves, no solo indicadores) para 8 combinaciones de filtros: sin filtros, 2018+SP, 2018, SP, 2016, 2017, 2016+SP y 2018+RR. **Las 8 respuestas son idénticas.**

| Cifra | Antes | Después |
|---|---:|---:|
| Sin filtros: Ventas | R$ 13.591.643,70 | R$ 13.591.643,70 |
| Sin filtros: Pedidos | 98.666 | 98.666 |
| Sin filtros: Ticket promedio | R$ 137,75 | R$ 137,75 |
| Sin filtros: Clientes | 95.420 | 95.420 |
| Sin filtros: Calificación promedio | 4,03 | 4,03 |
| Sin filtros: Entregas tardías | 8,11 % | 8,11 % |
| Año 2018: Ventas | R$ 7.386.050,80 | R$ 7.386.050,80 |
| Año 2018: Pedidos | 53.775 | 53.775 |
| Año 2018: Ticket promedio | R$ 137,35 | R$ 137,35 |
| Año 2018 + SP: Ventas | R$ 2.975.757,23 | R$ 2.975.757,23 |
| Año 2018 + SP: Pedidos | 23.741 | 23.741 |
| Año 2018 + SP: Ticket promedio | R$ 125,34 | R$ 125,34 |

## 5. Después de optimizar

### 5.1 Prueba 1: sin filtros (año=todos, estado=todos) — primera visita

| Etapa / consulta | Antes (s) | Después (s) |
|---|---:|---:|
| Conexión Supabase (única) | (incluida en cada consulta) | 0.419 |
| indicadores | 4.299 | 0.322 |
| ventas_por_mes | 1.197 | 0.066 |
| categorias | 0.932 | 0.084 |
| estados | 1.230 | 0.065 |
| pagos | 1.310 | 0.069 |
| entrega_por_mes | 0.924 | 0.085 |
| satisfaccion | 1.699 | 0.131 |
| vendedores | 1.336 | 0.071 |
| **Página completa `/api/datos` (servidor)** | **12.929** | **1.313** |
| Página completa `/api/datos` (cliente HTTP) | 12.935 | 1.320 |
| `/api/filtros` (servidor) | 1.476 | 0.750 |

Mejora de la página completa sin filtros: de 12,929 s a 1,313 s (aproximadamente **9,8 veces más rápida**).

### 5.2 Prueba 2: filtro año 2018 y estado SP (`anio=2018&estado=SP`) — primera visita

| Etapa / consulta | Antes (s) | Después (s) |
|---|---:|---:|
| Conexión Supabase (única) | (incluida en cada consulta) | 0.494 |
| indicadores | 1.140 | 0.287 |
| ventas_por_mes | 0.663 | 0.080 |
| categorias | 0.581 | 0.076 |
| estados | 0.694 | 0.074 |
| pagos | 0.867 | 0.074 |
| entrega_por_mes | 0.817 | 0.080 |
| satisfaccion | 1.001 | 0.152 |
| vendedores | 0.730 | 0.078 |
| **Página completa `/api/datos` (servidor)** | **6.495** | **1.398** |
| Página completa `/api/datos` (cliente HTTP) | 6.498 | 1.403 |

Mejora de la página completa con filtro 2018+SP: de 6,495 s a 1,398 s (aproximadamente **4,6 veces más rápida**).

### 5.3 Segunda visita con los mismos filtros (caché de 10 minutos)

| Petición | Tiempo en servidor (s) | Tiempo de cliente HTTP (s) |
|---|---:|---:|
| `/api/datos` (sin filtros, repetición) | 0.000 (caché) | 0.0318 |
| `/api/datos?anio=2018&estado=SP` (repetición) | 0.000 (caché) | 0.0132 |
| `/api/filtros` (repetición) | 0.000 (caché) | 0.0037 |

En la segunda visita no se abre conexión a Supabase ni se ejecuta ninguna consulta.

## 6. Conclusión

- La página completa sin filtros pasó de **12,929 s** a **1,313 s** en la primera visita y a ~**0,03 s** en visitas repetidas dentro de los 10 minutos.
- Con el filtro 2018+SP pasó de **6,495 s** a **1,398 s** en la primera visita y a ~**0,01 s** en visitas repetidas.
- Ninguna cifra, ruta, contrato JSON ni elemento de diseño cambió.
