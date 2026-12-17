# Reporte de validación

Esquema evaluado: `limpio` (y `crudo` como referencia).
Base de datos: `olist.duckdb`.
No se modificó ninguna tabla.

## Resultado de las 8 reglas

| # | Regla | Resultado | Cifra |
|---|-------|-----------|-------|
| 1 | limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite | APROBADA | 99,441 filas (crudo: 99,441), id_pedido repetidos: 0 |
| 2 | limpio.items tiene las mismas filas que crudo.items | APROBADA | 112,650 filas (crudo: 112,650) |
| 3 | La suma de precio y flete en limpio.items es igual a crudo.items | APROBADA | precio limpio=13,591,643.70 crudo=13,591,643.70 | flete limpio=2,256,599.44 crudo=2,256,599.44 |
| 4 | La suma de total_pagado en limpio.pagos es igual a payment_value en crudo.pagos | APROBADA | limpio=16,008,872.12 crudo=16,008,872.12 |
| 5 | En limpio.resenas y limpio.pagos, id_pedido no se repite | APROBADA | resenas repetidos: 0, pagos repetidos: 0 |
| 6 | Calificaciones entre 1 y 5, y no hay precios ni fletes negativos | APROBADA | calificaciones fuera de rango: 0, precios negativos: 0, fletes negativos: 0 |
| 7 | Ningún pedido tiene fecha_entrega anterior a fecha_compra | APROBADA | pedidos con entrega antes de compra: 0 |
| 8 | Todo item encuentra su pedido, producto y vendedor | APROBADA | items sin pedido: 0, sin producto: 0, sin vendedor: 0 |

## Sumas (reglas 3 y 4)

| Medida | limpio | crudo |
|---|---:|---:|
| Suma de precio | 13,591,643.70 | 13,591,643.70 |
| Suma de flete | 2,256,599.44 | 2,256,599.44 |
| Suma de total_pagado / payment_value | 16,008,872.12 | 16,008,872.12 |

## Conclusión

Todas las 8 reglas están **APROBADA**. El esquema limpio es consistente con el esquema crudo y cumple las reglas de negocio verificadas.
