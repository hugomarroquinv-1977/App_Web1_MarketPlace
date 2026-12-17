"""03_validar.py - Comprueba reglas de negocio sobre el esquema limpio.

No modifica ninguna tabla. Cada regla termina en APROBADA o FALLIDA con su cifra.
"""
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "olist.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

resultados = []

def regla(nombre, aprobada, cifra, detalle=""):
    estado = "APROBADA" if aprobada else "FALLIDA"
    resultados.append((nombre, estado, cifra, detalle))
    print(f"{nombre}: {estado} | {cifra}{' - ' + detalle if detalle else ''}")

# Regla 1: pedidos tiene mismas filas que crudo y id_pedido no se repite
r1_rows = con.execute("SELECT COUNT(*) FROM limpio.pedidos").fetchone()[0]
r1_crudo = con.execute("SELECT COUNT(*) FROM crudo.pedidos").fetchone()[0]
r1_dup = con.execute("SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.pedidos GROUP BY id_pedido HAVING COUNT(*) > 1)").fetchone()[0]
regla("R1 - pedidos filas e id_pedido unico",
      r1_rows == r1_crudo and r1_dup == 0,
      f"{r1_rows} filas (crudo: {r1_crudo}), id_pedido repetidos: {r1_dup}")

# Regla 2: items tiene mismas filas que crudo
r2_rows = con.execute("SELECT COUNT(*) FROM limpio.items").fetchone()[0]
r2_crudo = con.execute("SELECT COUNT(*) FROM crudo.items").fetchone()[0]
regla("R2 - items filas iguales a crudo",
      r2_rows == r2_crudo,
      f"{r2_rows} filas (crudo: {r2_crudo})")

# Regla 3: suma de precio y flete iguales entre limpio y crudo
r3_precio_l = con.execute("SELECT SUM(precio) FROM limpio.items").fetchone()[0]
r3_precio_c = con.execute("SELECT SUM(CAST(price AS DECIMAL(12,2))) FROM crudo.items").fetchone()[0]
r3_flete_l = con.execute("SELECT SUM(flete) FROM limpio.items").fetchone()[0]
r3_flete_c = con.execute("SELECT SUM(CAST(freight_value AS DECIMAL(12,2))) FROM crudo.items").fetchone()[0]
r3_ok = (r3_precio_l == r3_precio_c) and (r3_flete_l == r3_flete_c)
regla("R3 - suma precio y flete iguales limpio vs crudo",
      r3_ok,
      f"precio limpio={r3_precio_l:,.2f} crudo={r3_precio_c:,.2f} | flete limpio={r3_flete_l:,.2f} crudo={r3_flete_c:,.2f}")

# Regla 4: suma de total_pagado en limpio.pagos igual a suma de payment_value en crudo.pagos
r4_pago_l = con.execute("SELECT SUM(total_pagado) FROM limpio.pagos").fetchone()[0]
r4_pago_c = con.execute("SELECT SUM(CAST(payment_value AS DECIMAL(12,2))) FROM crudo.pagos").fetchone()[0]
r4_ok = r4_pago_l == r4_pago_c
regla("R4 - suma total_pagado igual a payment_value",
      r4_ok,
      f"limpio={r4_pago_l:,.2f} crudo={r4_pago_c:,.2f}")

# Regla 5: id_pedido no se repite en limpio.resenas ni en limpio.pagos
r5_rep = con.execute("SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.resenas GROUP BY id_pedido HAVING COUNT(*) > 1)").fetchone()[0]
r5_pag = con.execute("SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.pagos GROUP BY id_pedido HAVING COUNT(*) > 1)").fetchone()[0]
regla("R5 - id_pedido unico en resenas y pagos",
      r5_rep == 0 and r5_pag == 0,
      f"resenas repetidos: {r5_rep}, pagos repetidos: {r5_pag}")

# Regla 6: calificaciones entre 1 y 5, y no hay precios ni fletes negativos
r6_cal_baja = con.execute("SELECT COUNT(*) FROM limpio.resenas WHERE calificacion < 1 OR calificacion > 5").fetchone()[0]
r6_precio_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE precio < 0").fetchone()[0]
r6_flete_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE flete < 0").fetchone()[0]
r6_ok = r6_cal_baja == 0 and r6_precio_neg == 0 and r6_flete_neg == 0
regla("R6 - calificaciones 1-5 y precios/fletes no negativos",
      r6_ok,
      f"calificaciones fuera de rango: {r6_cal_baja}, precios negativos: {r6_precio_neg}, fletes negativos: {r6_flete_neg}")

# Regla 7: ningun pedido tiene fecha_entrega anterior a fecha_compra
r7_bad = con.execute("SELECT COUNT(*) FROM limpio.pedidos WHERE fecha_entrega IS NOT NULL AND fecha_compra IS NOT NULL AND fecha_entrega < fecha_compra").fetchone()[0]
regla("R7 - fecha_entrega no anterior a fecha_compra",
      r7_bad == 0,
      f"pedidos con entrega antes de compra: {r7_bad}")

# Regla 8: todo item encuentra pedido, producto y vendedor
r8_no_pedido = con.execute("""SELECT COUNT(*) FROM limpio.items i
WHERE NOT EXISTS (SELECT 1 FROM limpio.pedidos p WHERE p.id_pedido = i.id_pedido)""").fetchone()[0]
r8_no_producto = con.execute("""SELECT COUNT(*) FROM limpio.items i
WHERE NOT EXISTS (SELECT 1 FROM limpio.productos pr WHERE pr.id_producto = i.id_producto)""").fetchone()[0]
r8_no_vendedor = con.execute("""SELECT COUNT(*) FROM limpio.items i
WHERE NOT EXISTS (SELECT 1 FROM limpio.vendedores v WHERE v.id_vendedor = i.id_vendedor)""").fetchone()[0]
r8_ok = r8_no_pedido == 0 and r8_no_producto == 0 and r8_no_vendedor == 0
regla("R8 - todo item encuentra pedido, producto y vendedor",
      r8_ok,
      f"items sin pedido: {r8_no_pedido}, sin producto: {r8_no_producto}, sin vendedor: {r8_no_vendedor}")

con.close()

print("\nValidacion completada.")
