# Arquitectura de la aplicación Flask — Pipeline Olist

## 1. Árbol de carpetas y archivos de `app/`

```
app/
├── main.py                     # Punto de entrada. Inicia Flask en http://localhost:5000
├── models/
│   ├── __init__.py
│   ├── db.py                   # Conexión de solo lectura a olist.duckdb (cierra tras cada consulta)
│   └── estado.py               # Lectura de estados de ejecución, filas de tablas y cifras grandes
├── controllers/
│   ├── __init__.py
│   ├── pipeline.py             # Rutas de ejecución de scripts y pipeline completo
│   └── estado.py               # Rutas de consulta de base de datos e informes
├── views/
│   └── templates/
│       ├── base.html           # Plantilla base con navbar y bloques reutilizables
│       ├── index.html          # Pantalla principal: botones, estados, panel BD, pestañas de informes
│       ├── reporte_inventario.html
│       ├── reporte_bitacora.html
│       └── reporte_validacion.html
└── static/
    ├── style.css               # Estilos: colores para estados, panel sobrio en español
    └── app.js                  # Interactividad: botones, actualización de estados, pestañas
```

## 2. Responsabilidad de cada archivo

| Archivo | Responsabilidad |
|---|---|
| `app/main.py` | Crea la app Flask, registra blueprints, inicia el servidor en `localhost:5000`. No contiene lógica de negocio. |
| `app/models/__init__.py` | Paquete de modelos. |
| `app/models/db.py` | Abre conexión de solo lectura a `olist.duckdb`, ejecuta consultas, cierra la conexión tras cada uso. |
| `app/models/estado.py` | Funciones para leer: estado de ejecución de cada script, filas por tabla/esquema, cifras grandes (filas de hechos_ventas, suma de precio), contenido de informes Markdown. |
| `app/controllers/__init__.py` | Paquete de controladores. |
| `app/controllers/pipeline.py` | Rutas para ejecutar `01_perfilar.py`, `02_limpiar.py`, `03_validar.py`, `04_modelar.py` y "pipeline completo" como procesos aparte. Devuelve JSON con estado, hora y duración. |
| `app/controllers/estado.py` | Rutas para consultar filas de tablas, cifras grandes y contenido de informes (`inventario.md`, `bitacora.md`, `reporte_validacion.md`). |
| `app/views/templates/base.html` | Plantilla base con estructura común (navbar, contenedor, bloques de contenido). |
| `app/views/templates/index.html` | Pantalla principal: 4 botones + pipeline completo, estados al lado de cada botón, panel "Estado de la base de datos", 3 pestañas de informes. |
| `app/views/templates/reporte_inventario.html` | Muestra el contenido de `reportes/inventario.md`. |
| `app/views/templates/reporte_bitacora.html` | Muestra el contenido de `reportes/bitacora.md`. |
| `app/views/templates/reporte_validacion.html` | Muestra el contenido de `reportes/reporte_validacion.md`. |
| `app/static/style.css` | Estilos visuales: colores para estados (sin ejecutar, correcto, con error), diseño sobrio en español, legible en portátil. |
| `app/static/app.js` | Lógica de frontend: llamar a rutas de ejecución, actualizar estados sin recargar, alternar pestañas de informes. |

## 3. Rutas de Flask y datos entregados a la vista

| Ruta | Método | Controlador | Datos entregados a la vista |
|---|---|---|---|
| `/` | GET | `estado.index` | Renderiza `index.html` con estado inicial de botones, filas de tablas y cifras grandes. |
| `/api/estado` | GET | `estado.estado_ejecucion` | JSON: estado de cada script (sin ejecutar/correcto/error), hora última ejecución, duración. |
| `/api/ejecutar/<script>` | POST | `pipeline.ejecutar_script` | Ejecuta el script dado como proceso aparte. JSON: resultado (correcto/error), hora, duración. |
| `/api/ejecutar_pipeline` | POST | `pipeline.ejecutar_pipeline` | Ejecuta los 4 scripts en orden, detiene si uno falla. JSON: resultado por etapa. |
| `/api/db/filas` | GET | `estado.filas_tablas` | JSON: filas de cada tabla de crudo, limpio y estrella. |
| `/api/db/cifras_grandes` | GET | `estado.cifras_grandes` | JSON: filas de `hechos_ventas` y suma de precio. |
| `/api/informe/<nombre>` | GET | `estado.leer_informe` | JSON: contenido Markdown del informe solicitado (`inventario`, `bitacora`, `validacion`). |

## 4. Reglas de diseño respetadas

- **MVC**: models (lógica de DB y estado), controllers (rutas Flask), views/templates (HTML), static (CSS/JS).
- **Solo lectura**: `db.py` abre `olist.duckdb` en modo read_only y cierra la conexión tras cada consulta.
- **Procesos aparte**: cada script de `pipeline/` se ejecuta como subprocess con el mismo Python del proyecto (`uv run`).
- **Sin IA**: la aplicación solo ejecuta scripts y muestra resultados; no incluye agentes de IA.
- **Botón "4. Modelar" deshabilitado**: si `reportes/reporte_validacion.md` no existe o contiene alguna regla FALLIDA.
- **Panel de base de datos**: filas por tabla de los 3 esquemas + cifras grandes (filas de hechos_ventas, suma de precio).
- **Tres pestañas**: Inventario, Bitácora, Reporte de validación.
