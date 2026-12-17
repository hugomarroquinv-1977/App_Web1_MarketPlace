"""Consultas de negocio para el tablero analítico.

Una función por pregunta de negocio (7) + una para indicadores + una para filtros.
Todas reciben anio y estado opcionales y usan parámetros (%s).
Respeta las definiciones de negocio de AGENTS.md.

Desde la optimización de velocidad:
- Las consultas leen de las tablas resumen del esquema estrella (creadas por
  pipeline/06_resumenes_supabase.py) en lugar de recorrer hechos_ventas completa.
- Cada función acepta una conexión opcional (conn); obtener_datos() abre una
  sola conexión por petición, la comparte con todas las consultas y la cierra
  al terminar.
- Los resultados por combinación de filtros se guardan en memoria 10 minutos
  (igual que las listas de años y estados).
"""
import threading
import time

from .db import get_conexion

_TTL_CACHE_SEGUNDOS = 600
_cache_datos = {}
_cache_filtros = {"valor": None, "expira": 0.0}
_cerrojo = threading.Lock()


def _log_tiempo(nombre, segundos):
    """Escribe en la consola el tiempo de una etapa del tablero."""
    print(f"[tiempo] {nombre}: {segundos:.3f} s", flush=True)


def _normalizar_filtros(anio, estado):
    """Normaliza los filtros a None (todos) o su valor como texto."""
    a = None
    if anio is not None and str(anio).strip() != "" and str(anio).lower() != "todos":
        a = str(anio).strip()
    e = None
    if estado is not None and str(estado).strip() != "" and str(estado).lower() != "todos":
        e = str(estado).strip()
    return a, e


def _filtros_resumen(anio, estado):
    """Cláusula WHERE y parámetros sobre las columnas anio y estado_cliente."""
    a, e = _normalizar_filtros(anio, estado)
    where = []
    params = []
    if a is not None:
        where.append("anio = %s")
        params.append(int(a))
    if e is not None:
        where.append("estado_cliente = %s")
        params.append(e)
    if where:
        return " WHERE " + " AND ".join(where), params
    return "", params


def indicadores(anio=None, estado=None, conn=None):
    """Indicadores globales del tablero."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT
                COALESCE(SUM(ventas), 0),
                COALESCE(SUM(flete), 0),
                COALESCE(SUM(pedidos), 0),
                COALESCE(SUM(suma_calificacion), 0),
                COALESCE(SUM(filas_con_calificacion), 0),
                COALESCE(SUM(pedidos_tardios), 0),
                COALESCE(SUM(pedidos_con_dias), 0)
            FROM estrella.resumen_ventas_anio_estado
            {filtro}
            """,
            params,
        )
        row = cur.fetchone()
        ventas = float(row[0]) if row[0] else 0.0
        flete = float(row[1]) if row[1] else 0.0
        pedidos = int(row[2]) if row[2] else 0
        suma_calificacion = row[3] if row[3] else 0
        filas_con_calificacion = int(row[4]) if row[4] else 0
        entregas_tardias = int(row[5]) if row[5] else 0
        pedidos_con_dias = int(row[6]) if row[6] else 0

        ticket_promedio = (ventas / pedidos) if pedidos > 0 else 0.0
        calificacion_promedio = (
            float(suma_calificacion) / filas_con_calificacion
            if filas_con_calificacion > 0
            else 0.0
        )
        porcentaje_tardio = (
            (entregas_tardias / pedidos_con_dias * 100) if pedidos_con_dias > 0 else 0.0
        )

        cur.execute(
            f"""
            SELECT COUNT(DISTINCT id_cliente_unico)
            FROM estrella.resumen_clientes_anio_estado
            {filtro}
            """,
            params,
        )
        row_clientes = cur.fetchone()
        clientes = int(row_clientes[0]) if row_clientes else 0

        cur.close()
    finally:
        if propia:
            conn.close()

    return {
        "ventas": round(ventas, 2),
        "flete": round(flete, 2),
        "pedidos": pedidos,
        "ticket_promedio": round(ticket_promedio, 2),
        "clientes": clientes,
        "calificacion_promedio": round(calificacion_promedio, 2),
        "porcentaje_entrega_tardia": round(porcentaje_tardio, 2),
    }


def ventas_por_mes(anio=None, estado=None, conn=None):
    """Evolución mensual de ventas y pedidos."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT anio, mes,
                   COALESCE(SUM(ventas), 0),
                   COALESCE(SUM(pedidos), 0)
            FROM estrella.resumen_ventas_mes_estado
            {filtro}
            GROUP BY anio, mes
            ORDER BY anio, mes
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    return [
        {
            "mes": f"{int(r[0]):04d}-{int(r[1]):02d}",
            "ventas": round(float(r[2]), 2),
            "pedidos": int(r[3]),
        }
        for r in rows
    ]


def categorias(anio=None, estado=None, conn=None):
    """Top 10 categorías con ventas y porcentaje acumulado (Pareto)."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT categoria_ingles,
                   COALESCE(SUM(ventas), 0)
            FROM estrella.resumen_categorias_anio_estado
            {filtro}
            GROUP BY categoria_ingles
            ORDER BY SUM(ventas) DESC
            LIMIT 10
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    total = sum(float(r[1]) for r in rows) if rows else 0
    acumulado = 0.0
    resultado = []
    for r in rows:
        ventas_cat = float(r[1])
        acumulado += ventas_cat
        pct_acum = round((acumulado / total * 100), 2) if total > 0 else 0.0
        resultado.append({
            "categoria": r[0],
            "ventas": round(ventas_cat, 2),
            "porcentaje_acumulado": pct_acum,
        })
    return resultado


def estados(anio=None, estado=None, conn=None):
    """Top 10 estados de clientes con cantidad de pedidos."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT estado_cliente,
                   COALESCE(SUM(pedidos), 0)
            FROM estrella.resumen_ventas_anio_estado
            {filtro}
            GROUP BY estado_cliente
            ORDER BY SUM(pedidos) DESC, estado_cliente ASC
            LIMIT 10
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    return [
        {"estado": r[0], "pedidos": int(r[1])}
        for r in rows
    ]


def pagos(anio=None, estado=None, conn=None):
    """Tipo de pago y porcentaje de pedidos (por pedido, no por producto)."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT tipo_pago_principal,
                   COALESCE(SUM(pedidos), 0)
            FROM estrella.resumen_pagos_anio_estado
            {filtro}
            GROUP BY tipo_pago_principal
            ORDER BY SUM(pedidos) DESC
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    total = sum(int(r[1]) for r in rows) if rows else 0
    return [
        {
            "tipo": r[0],
            "porcentaje_pedidos": round((int(r[1]) / total * 100), 2) if total > 0 else 0.0,
        }
        for r in rows
    ]


def entrega_por_mes(anio=None, estado=None, conn=None):
    """Días promedio de entrega y % tardío por mes."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT anio, mes,
                   COALESCE(
                       SUM(suma_dias_entrega)::numeric
                       / NULLIF(SUM(pedidos_con_dias)::numeric, 0),
                       0
                   ) AS dias_promedio,
                   COALESCE(SUM(pedidos_tardios), 0),
                   COALESCE(SUM(pedidos_con_dias), 0)
            FROM estrella.resumen_entrega_mes_estado
            {filtro}
            GROUP BY anio, mes
            ORDER BY anio, mes
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    return [
        {
            "mes": f"{int(r[0]):04d}-{int(r[1]):02d}",
            "dias_promedio": round(float(r[2]), 2) if r[2] else 0.0,
            "porcentaje_tardio": round((int(r[3]) / int(r[4]) * 100), 2) if r[4] else 0.0,
        }
        for r in rows
    ]


def satisfaccion(anio=None, estado=None, conn=None):
    """Distribución de calificaciones 1-5 y promedio a tiempo vs tardía."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT calificacion, COALESCE(SUM(pedidos), 0)
            FROM estrella.resumen_satisfaccion_anio_estado
            {filtro}
            GROUP BY calificacion
            ORDER BY calificacion
            """,
            params,
        )
        filas_dist = cur.fetchall()

        cur.execute(
            f"""
            SELECT
                SUM(CASE WHEN entrega_tardia = FALSE THEN calificacion * pedidos ELSE 0 END)::numeric
                    / NULLIF(SUM(CASE WHEN entrega_tardia = FALSE THEN pedidos ELSE 0 END)::numeric, 0),
                SUM(CASE WHEN entrega_tardia = TRUE THEN calificacion * pedidos ELSE 0 END)::numeric
                    / NULLIF(SUM(CASE WHEN entrega_tardia = TRUE THEN pedidos ELSE 0 END)::numeric, 0)
            FROM estrella.resumen_satisfaccion_anio_estado
            {filtro}
            """,
            params,
        )
        row_prom = cur.fetchone()
        cur.close()
    finally:
        if propia:
            conn.close()

    distribucion = {}
    for r in filas_dist:
        distribucion[str(int(r[0]))] = int(r[1])

    return {
        "distribucion": distribucion,
        "promedio_a_tiempo": round(float(row_prom[0]), 2) if row_prom[0] else None,
        "promedio_tardia": round(float(row_prom[1]), 2) if row_prom[1] else None,
    }


def vendedores(anio=None, estado=None, conn=None):
    """Top 10 vendedores con ciudad, estado, ventas y pedidos."""
    filtro, params = _filtros_resumen(anio, estado)
    propia = conn is None
    if propia:
        conn = get_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT vendedor_ciudad, vendedor_estado,
                   COALESCE(SUM(ventas), 0),
                   COALESCE(SUM(pedidos), 0)
            FROM estrella.resumen_vendedores_anio_estado
            {filtro}
            GROUP BY vendedor_ciudad, vendedor_estado
            ORDER BY SUM(ventas) DESC
            LIMIT 10
            """,
            params,
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        if propia:
            conn.close()

    return [
        {
            "ciudad": r[0],
            "estado": r[1],
            "ventas": round(float(r[2]), 2),
            "pedidos": int(r[3]),
        }
        for r in rows
    ]


def filtros_disponibles():
    """Años y estados disponibles para los filtros del tablero (con caché 10 min)."""
    inicio = time.perf_counter()
    ahora = time.monotonic()
    with _cerrojo:
        if _cache_filtros["valor"] is not None and _cache_filtros["expira"] > ahora:
            _log_tiempo(
                "petición /api/filtros (caché) página completa",
                time.perf_counter() - inicio,
            )
            return _cache_filtros["valor"]

    t0 = time.perf_counter()
    conn = get_conexion()
    _log_tiempo("conexión Supabase", time.perf_counter() - t0)
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT anio FROM estrella.dim_fecha ORDER BY anio")
        anios = [int(r[0]) for r in cur.fetchall()]
        cur.execute("SELECT DISTINCT estado FROM estrella.dim_cliente ORDER BY estado")
        estados = [r[0] for r in cur.fetchall()]
        cur.close()
    finally:
        conn.close()

    resultado = {"anios": anios, "estados": estados}
    with _cerrojo:
        _cache_filtros["valor"] = resultado
        _cache_filtros["expira"] = time.monotonic() + _TTL_CACHE_SEGUNDOS

    _log_tiempo(
        "petición /api/filtros página completa",
        time.perf_counter() - inicio,
    )
    return resultado


def obtener_datos(anio=None, estado=None):
    """Ejecuta todas las consultas del tablero con una sola conexión y caché.

    - Una conexión a Supabase para todas las consultas de la petición, cerrada
      siempre al terminar.
    - Caché en memoria de 10 minutos por combinación de filtros (año, estado).
    - Registra en la consola el tiempo de cada consulta y el total de la página.
    """
    inicio = time.perf_counter()
    a, e = _normalizar_filtros(anio, estado)
    clave = (int(a) if a is not None else None, e)
    etiqueta = f"anio={a or 'todos'}, estado={e or 'todos'}"
    ahora = time.monotonic()

    with _cerrojo:
        entrada = _cache_datos.get(clave)
        if entrada is not None and entrada[0] > ahora:
            _log_tiempo(
                f"petición /api/datos ({etiqueta}) caché página completa",
                time.perf_counter() - inicio,
            )
            return entrada[1]

    t0 = time.perf_counter()
    conn = get_conexion()
    _log_tiempo("conexión Supabase", time.perf_counter() - t0)

    consultas = [
        ("indicadores", indicadores),
        ("ventas_por_mes", ventas_por_mes),
        ("categorias", categorias),
        ("estados", estados),
        ("pagos", pagos),
        ("entrega_por_mes", entrega_por_mes),
        ("satisfaccion", satisfaccion),
        ("vendedores", vendedores),
    ]
    resultado = {}
    try:
        for nombre, funcion in consultas:
            t0 = time.perf_counter()
            resultado[nombre] = funcion(anio, estado, conn=conn)
            _log_tiempo(f"consulta {nombre}", time.perf_counter() - t0)
    finally:
        conn.close()

    _log_tiempo(
        f"petición /api/datos ({etiqueta}) página completa",
        time.perf_counter() - inicio,
    )

    with _cerrojo:
        momento = time.monotonic()
        expirados = [k for k, v in _cache_datos.items() if v[0] <= momento]
        for k in expirados:
            _cache_datos.pop(k, None)
        _cache_datos[clave] = (momento + _TTL_CACHE_SEGUNDOS, resultado)

    return resultado
