# Plan de trabajo del proyecto

## 1. Perfilador

**Qué recibe:**
- Los 8 archivos CSV de la carpeta `Insumos/` (sin modificar).

**Tareas en orden:**
1. Cargar cada CSV al esquema `crudo` de `olist.duckdb`, todas las columnas como texto.
2. No corregir nada; solo describir lo que se encuentra.
3. Escribir `reportes/inventario.md` con el inventario de calidad de cada tabla.
4. Reportar cifras exactas, nunca aproximadas.

**Qué entrega:**
- `reportes/inventario.md` con el inventario exacto de cada tabla (filas, columnas, nulos, tipos, formato).

**Cómo se comprueba que terminó:**
- Existe `reportes/inventario.md`.
- El esquema `crudo` de `olist.duckdb` contiene las 8 tablas cargadas tal cual llegan.

---

## 2. Limpiador

**Qué recibe:**
- El esquema `crudo` ya cargado en `olist.duckdb`.
- El inventario de calidad en `reportes/inventario.md`.

**Tareas en orden:**
1. Crear el esquema `limpio` en `olist.duckdb` a partir de `crudo`.
2. Nunca modificar el esquema `crudo`.
3. Aplicar solo las decisiones de limpieza que el usuario indique. Si encuentra otro problema, reportarlo y preguntar antes de actuar.
4. Escribir `reportes/bitacora.md` con cada decisión anotada: tabla, columna, qué se hizo, por qué y cuántas filas afectó.
5. Nunca borrar filas sin dejarlo escrito en `reportes/bitacora.md`.

**Qué entrega:**
- Esquema `limpio` en `olist.duckdb`.
- `reportes/bitacora.md` con el registro de todas las decisiones de limpieza.

**Cómo se comprueba que terminó:**
- Existe `reportes/bitacora.md`.
- El esquema `limpio` existe en `olist.duckdb` y el esquema `crudo` sigue intacto.

---

## 3. Validador

**Qué recibe:**
- El esquema `limpio` en `olist.duckdb`.

**Tareas en orden:**
1. Aplicar las reglas de negocio que el usuario indique sobre la capa limpio (y luego la capa estrella, cuando exista).
2. No modificar ninguna tabla.
3. Escribir `reportes/reporte_validacion.md`.
4. Cada regla termina en APROBADA o FALLIDA, con la cifra que lo demuestra.
5. Si una regla falla, explicar cuántas filas la incumplen y mostrar 5 ejemplos.

**Qué entrega:**
- `reportes/reporte_validacion.md` con el resultado de cada regla.

**Cómo se comprueba que terminó:**
- Existe `reportes/reporte_validacion.md`.
- Cada regla tiene un veredicto APROBADA o FALLIDA con su cifra.

---

## 4. Modelador

**Qué recibe:**
- El esquema `limpio` en `olist.duckdb` (validado).

**Tareas en orden:**
1. Crear el esquema `estrella` en `olist.duckdb` con una tabla de hechos y sus dimensiones.
2. Leer únicamente del esquema `limpio`.
3. El grano de la tabla de hechos es un producto dentro de un pedido.
4. Ninguna unión puede aumentar el número de filas.
5. Al terminar, comparar el número de filas y la suma de precio contra el esquema limpio.

**Qué entrega:**
- Esquema `estrella` en `olist.duckdb` (tabla de hechos + dimensiones).
- Comparación de filas y suma de precio entre `limpio` y `estrella`.

**Cómo se comprueba que terminó:**
- Existe el esquema `estrella` en `olist.duckdb`.
- El número de filas y la suma de precio coinciden entre `limpio` y `estrella`.

---

## 5. Arquitecto

**Qué recibe:**
- `AGENTS.md` (reglas de la aplicación MVC y pantalla principal).
- Los archivos de `.opencode/agents`.

**Tareas en orden:**
1. Escribir `reportes/arquitectura.md`.
2. Crear las carpetas vacías de la aplicación dentro de `app/`: `models`, `controllers`, `views/templates`, `static`.
3. Definir cada archivo y su responsabilidad, cada ruta de Flask, y qué datos entrega cada ruta a la vista.
4. No escribir la lógica ni las páginas (eso es del backend y del frontend).

**Qué entrega:**
- `reportes/arquitectura.md`.
- Carpetas vacías `app/models`, `app/controllers`, `app/views/templates`, `app/static`.

**Cómo se comprueba que terminó:**
- Existe `reportes/arquitectura.md`.
- Existen las 4 carpetas vacías de la aplicación.

---

## 6. Backend

**Qué recibe:**
- `reportes/arquitectura.md` (definido por el arquitecto).
- Los scripts de la carpeta `pipeline` (no se modifican).

**Tareas en orden:**
1. Programar `app/models` (lógica).
2. Programar `app/controllers` (rutas de Flask).
3. Programar `app/main.py` (inicia en http://localhost:5000).
4. No modificar los scripts de `pipeline` ni las plantillas HTML.
5. Cumplir las reglas de la aplicación de AGENTS.md: cada script se ejecuta como proceso aparte, la aplicación consulta `olist.duckdb` en modo solo lectura y cierra la conexión después de cada consulta.
6. Probar cada ruta y mostrar el resultado.

**Qué entrega:**
- `app/models`, `app/controllers`, `app/main.py` funcionales.
- Resultado de la prueba de cada ruta.

**Cómo se comprueba que terminó:**
- La aplicación arranca con `uv run app/main.py`.
- Cada ruta definida responde correctamente.

---

## 7. Frontend

**Qué recibe:**
- `reportes/arquitectura.md` (rutas y datos que entrega cada una).
- Los modelos y controladores del backend (no se modifican).

**Tareas en orden:**
1. Construir `app/views/templates` (páginas HTML).
2. Construir `app/static` (estilos).
3. No modificar modelos ni controladores. Usar solo los datos que entregan las rutas definidas por el arquitecto.
4. Diseño claro y sobrio, en español, que se vea bien en un portátil.
5. Todo estado debe verse sin leer código: colores y textos para "sin ejecutar", "correcto" y "con error".

**Qué entrega:**
- `app/views/templates` y `app/static` completos.

**Cómo se comprueba que terminó:**
- La pantalla principal se carga en http://localhost:5000.
- Los botones, estados, panel de base de datos y pestañas de informes se ven correctamente.

---

## Orden de trabajo y dependencias

```
Perfilador ──► Limpiador ──► Validador ──► Modelador
                                                   │
                                                   ▼
                                                Arquitecto ──► Backend ──► Frontend
```

**Dependencias:**
- **Perfilador** no depende de nadie. Es el primero.
- **Limpiador** depende del Perfilador (necesita el esquema `crudo` cargado y el inventario).
- **Validador** depende del Limpiador (necesita el esquema `limpio`).
- **Modelador** depende del Validador (necesita el esquema `limpio` validado; el botón "4. Modelar" de la app se deshabilita si hay reglas FALLIDA).
- **Arquitecto** no depende del pipeline de datos; puede trabajar en paralelo, pero necesita AGENTS.md (ya existe).
- **Backend** depende del Arquitecto (necesita `reportes/arquitectura.md` y las carpetas de la app creadas).
- **Frontend** depende del Arquitecto (necesita `reportes/arquitectura.md`) y del Backend (necesita los controladores que entregan los datos).

**Flujo completo:**
1. Perfilador → inventario + esquema crudo [TERMINADA — 13/12/2026]
2. Limpiador → esquema limpio + bitácora [TERMINADA — 13/12/2026]
3. Validador → reporte de validación [TERMINADA — 13/12/2026 — 8 reglas APROBADA]
4. Modelador → esquema estrella [TERMINADA — 13/12/2026 — 6 tablas, 0 huérfanas]
5. Arquitecto → arquitectura.md + carpetas de la app [TERMINADA — 13/12/2026 — 7 rutas Flask, 4 carpetas creadas]
6. Backend → app/main.py, controllers, models
7. Frontend → templates y static

---

## Estado de entregas

| Entrega | Subagente | Estado | Fecha | Cifras principales |
|---|---|---|---|---|
| 1 | Perfilador | TERMINADA | 13/12/2026 | 8 tablas crudas cargadas; 610 productos sin categoría; 789 review_id repetidos; 775 pedidos sin items; 1 pedido sin pago; 2 categorías sin traducción; 189 fechas inconsistentes; 96,096 customer_unique_id vs 99,441 customer_id |
| 2 | Limpiador | TERMINADA | 13/12/2026 | 7 tablas limpias; 610 productos categoria='sin_categoria'; 551 reseñas consolidadas (99,224→98,673); 4,446 pagos consolidados (103,886→99,440); 18 ciudades de vendedores truncadas; 189 pedidos con fecha_inconsistente=TRUE |
| 3 | Validador | TERMINADA | 13/12/2026 | 8 reglas APROBADA: R1 99,441 filas; R2 112,650 filas; R3 precio=13,591,643.70 flete=2,256,599.44; R4 total_pagado=16,008,872.12; R5 0 repetidos; R6 0 fuera de rango; R7 0 fechas mal; R8 0 huérfanos |
| 4 | Modelador | TERMINADA | 13/12/2026 | 6 tablas estrella: dim_cliente=99,441; dim_producto=32,951; dim_vendedor=3,095; dim_fecha=774; dim_pedido=99,441; hechos_ventas=112,650; filas y suma precio iguales a limpio.items; 0 huérfanas |
| 5 | Arquitecto | TERMINADA | 13/12/2026 | reportes/arquitectura.md; 7 rutas Flask definidas; 4 carpetas vacías creadas (models, controllers, views/templates, static) |
| 6 | Backend | Pendiente | — | — |
| 7 | Frontend | Pendiente | — | — |
| 8 | Publicación en Supabase | TERMINADA | 13/12/2026 | 6 tablas publicadas en esquema estrella: dim_cliente=99,441; dim_producto=32,951; dim_vendedor=3,095; dim_fecha=774; dim_pedido=99,441; hechos_ventas=112,650; suma precio=13,591,643.70; todas las filas y suma coinciden |
| 9 | Arquitectura del tablero | TERMINADA | 13/12/2026 | reportes/arquitectura_tablero.md; 4 rutas Flask definidas; carpeta tablero/ creada con 11 archivos vacíos |
| 10 | Backend del tablero | TERMINADA | 13/12/2026 | db.py, consultas.py, routes.py, __init__.py, api/index.py, iniciar_local.py creados y probados; /salud=ok; /api/datos sin filtros: ventas=13,591,643.70, pedidos=98,666, ticket=137.75, clientes=95,420, calif=4.03, entrega_tardia=8.11%, mes_mayor=2017-11 (1,010,271.37), cat_top=health_beauty (1,258,681.34), estado_top=SP (41,375), credit_card=75.49%; /api/datos?anio=2018: ventas=7,386,050.80 |
| 11 | Frontend del tablero | TERMINADA | 13/12/2026 | index.html (encabezado, filtros, 6 indicadores, 7 tarjetas, pie), style.css (diseño profesional, paleta requerida, rejilla 2/1 columnas), app.js (fetch a /api/filtros y /api/datos, 7 gráficos Chart.js, frases de lectura dinámicas, formato es-CO, manejo de carga/error). Página renderiza con status 200 y todos los elementos presentes. |