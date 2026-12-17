# Publicación en Supabase

Fecha de publicación: 13/12/2026

## Resultado

Publicación **completada con éxito**. El script `pipeline/05_publicar_supabase.py`:

- Leyó las 6 tablas del esquema estrella de `olist.duckdb` en modo solo lectura.
- Se conectó a Supabase con `sslmode=require`.
- Creó el esquema `estrella` (sin tocar el esquema `public`).
- Recreó cada tabla con tipos equivalentes de PostgreSQL.
- Insertó los datos en lotes de 5.000 filas con `execute_values`.
- Creó las llaves primarias de las dimensiones y los 5 índices de `hechos_ventas`.
- Comparó DuckDB contra Supabase: todo coincide.

## Tabla comparativa (DuckDB vs Supabase)

| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |
|---|---:|---:|---|
| dim_cliente | 99,441 | 99,441 | SÍ |
| dim_producto | 32,951 | 32,951 | SÍ |
| dim_vendedor | 3,095 | 3,095 | SÍ |
| dim_fecha | 774 | 774 | SÍ |
| dim_pedido | 99,441 | 99,441 | SÍ |
| hechos_ventas | 112,650 | 112,650 | SÍ |

## Suma de precio de hechos_ventas

| Motor | Suma de precio |
|---|---:|
| DuckDB | 13,591,643.70 |
| Supabase | 13,591,643.70 |

**Coincide: SÍ**

## Nota de rendimiento

La primera versión confirmaba (`commit`) tras cada lote de 5.000 filas (~70 confirmaciones), lo que era lento contra el pooler de Supabase. Se optimizó a una sola confirmación por tabla, reduciendo el tiempo de carga a aproximadamente un minuto.
