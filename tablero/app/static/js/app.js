"use strict";

// -------- Utilidades --------

function formatearNumero(valor, decimales = 0) {
  const n = Number(valor) || 0;
  const partes = n.toFixed(decimales).split(".");
  const enteros = partes[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const decimalesStr = decimales > 0 ? "," + partes[1] : "";
  return enteros + decimalesStr;
}

function formatearMoneda(valor) {
  return "R$ " + formatearNumero(valor, 2);
}

function mapearTipoPago(tipo) {
  const mapa = {
    credit_card: "Tarjeta de crédito",
    boleto: "Boleto bancario",
    voucher: "Bono",
    debit_card: "Tarjeta débito",
    not_defined: "No definido",
  };
  return mapa[tipo] || tipo;
}

// -------- Estado --------

let graficos = {};
const contenedorCargando = document.getElementById("cargando");
const zonaError = document.getElementById("zona-error");

function mostrarCargando(mostrar) {
  contenedorCargando.style.display = mostrar ? "flex" : "none";
}

function mostrarError(mensaje) {
  zonaError.textContent = mensaje;
  zonaError.style.display = mensaje ? "block" : "none";
}

function destruirGraficos() {
  Object.values(graficos).forEach((g) => {
    if (g && typeof g.destroy === "function") g.destroy();
  });
  graficos = {};
}

// -------- Filtros --------

const selectAnio = document.getElementById("filtro-anio");
const selectEstado = document.getElementById("filtro-estado");
const btnLimpiar = document.getElementById("btn-limpiar");

async function cargarFiltros() {
  try {
    const resp = await fetch("/api/filtros");
    const datos = await resp.json();
    if (datos.error) throw new Error(datos.error);

    selectAnio.innerHTML = '<option value="todos">Todos</option>';
    datos.anios.forEach((a) => {
      const o = document.createElement("option");
      o.value = a;
      o.textContent = a;
      selectAnio.appendChild(o);
    });

    selectEstado.innerHTML = '<option value="todos">Todos</option>';
    datos.estados.forEach((e) => {
      const o = document.createElement("option");
      o.value = e;
      o.textContent = e;
      selectEstado.appendChild(o);
    });
  } catch (e) {
    mostrarError("No se pudieron cargar los filtros: " + e.message);
  }
}

function obtenerFiltros() {
  const anio = selectAnio.value === "todos" ? null : selectAnio.value;
  const estado = selectEstado.value === "todos" ? null : selectEstado.value;
  return { anio, estado };
}

async function cargarDatos() {
  mostrarCargando(true);
  mostrarError("");
  destruirGraficos();

  const { anio, estado } = obtenerFiltros();
  const qs = new URLSearchParams();
  if (anio) qs.append("anio", anio);
  if (estado) qs.append("estado", estado);

  try {
    const resp = await fetch("/api/datos?" + qs.toString());
    const datos = await resp.json();
    if (datos.error) throw new Error(datos.error);

    renderizarTodo(datos);
  } catch (e) {
    mostrarError("Error al obtener los datos: " + e.message);
  } finally {
    mostrarCargando(false);
  }
}

// -------- Indicadores --------

function formatearIndicadores(d) {
  document.getElementById("val-ventas").textContent = formatearMoneda(d.ventas);
  document.getElementById("val-pedidos").textContent = formatearNumero(d.pedidos);
  document.getElementById("val-ticket").textContent = formatearMoneda(d.ticket_promedio);
  document.getElementById("val-clientes").textContent = formatearNumero(d.clientes);
  document.getElementById("val-calificacion").textContent = d.calificacion_promedio.toFixed(1);
  document.getElementById("val-entrega-tardia").textContent = d.porcentaje_entrega_tardia.toFixed(1) + " %";
}

// -------- Pregunta 1: ventas por mes --------

function dibujarVentasMes(datos) {
  const ctx = document.getElementById("grafico-ventas-mes").getContext("2d");
  const labels = datos.map((x) => x.mes);
  const valores = datos.map((x) => x.ventas);

  graficos.ventasMes = new Chart(ctx, {
    type: "line",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Ventas (R$)",
          data: valores,
          borderColor: "#22304C",
          backgroundColor: "rgba(34, 48, 76, 0.1)",
          fill: true,
          tension: 0.3,
          pointRadius: 2,
          pointHoverRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => "R$ " + formatearNumero(ctx.parsed.y, 0),
          },
        },
      },
      layout: {
        padding: { left: 40, right: 10, top: 10, bottom: 40 },
      },
      scales: {
        x: {
          ticks: {
            font: { size: 9 },
            maxRotation: 45,
            minRotation: 45,
            autoSkip: true,
            maxTicksLimit: 12,
          },
        },
        y: {
          ticks: {
            font: { size: 9 },
            callback: (v) => "R$ " + formatearNumero(v, 0),
          },
          title: { display: false },
        },
      },
    },
  });

  const mejor = datos.reduce((a, b) => (b.ventas > a.ventas ? b : a), datos[0]);
  document.getElementById("frase-p1").textContent =
    "En " + mejor.mes + " se registró la venta más alta: " + formatearMoneda(mejor.ventas) + ".";
}

// -------- Pregunta 2: Pareto categorías --------

function dibujarCategorias(datos) {
  const ctx = document.getElementById("grafico-categorias").getContext("2d");
  const labels = datos.map((x) => x.categoria);
  const valores = datos.map((x) => x.ventas);

  graficos.categorias = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Ventas (R$)",
          data: valores,
          backgroundColor: "#22304C",
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { callback: (v) => "R$ " + formatearNumero(v, 0) } },
      },
    },
  });

  const totalVentas = datos.reduce((s, x) => s + x.ventas, 0);
  const top = datos[0];
  const pct = totalVentas > 0 ? ((top.ventas / totalVentas) * 100).toFixed(1) : 0;
  document.getElementById("frase-p2").textContent =
    top.categoria + " concentra el " + pct + "% de las ventas (" + formatearMoneda(top.ventas) + ").";
}

// -------- Pregunta 3: estados --------

function dibujarEstados(datos) {
  const ctx = document.getElementById("grafico-estados").getContext("2d");
  const labels = datos.map((x) => x.estado);
  const valores = datos.map((x) => x.pedidos);

  graficos.estados = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Pedidos",
          data: valores,
          backgroundColor: "#22304C",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { ticks: { stepSize: 1 } },
      },
    },
  });

  const totalPedidos = datos.reduce((s, x) => s + x.pedidos, 0);
  const top = datos[0];
  const pct = totalPedidos > 0 ? ((top.pedidos / totalPedidos) * 100).toFixed(1) : 0;
  document.getElementById("frase-p3").textContent =
    top.estado + " concentra el " + pct + "% de los pedidos (" + top.pedidos + ").";
}

// -------- Pregunta 4: pagos (anillo) --------

function dibujarPagos(datos) {
  const ctx = document.getElementById("grafico-pagos").getContext("2d");
  const labels = datos.map((x) => mapearTipoPago(x.tipo));
  const valores = datos.map((x) => x.porcentaje_pedidos);

  graficos.pagos = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [
        {
          data: valores,
          backgroundColor: ["#22304C", "#B4552F", "#2E7D5B", "#5C6B85", "#8A97A8"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => ctx.label + ": " + ctx.parsed + "%",
          },
        },
      },
    },
  });

  const cc = datos.find((x) => x.tipo === "credit_card");
  const pctCC = cc ? cc.porcentaje_pedidos.toFixed(1) : 0;
  document.getElementById("frase-p4").textContent =
    "El " + pctCC + "% de los pedidos se pagan con tarjeta de crédito.";
}

// -------- Pregunta 5: entrega por mes --------

function dibujarEntrega(datos) {
  const ctx = document.getElementById("grafico-entrega").getContext("2d");
  const labels = datos.map((x) => x.mes);
  const dias = datos.map((x) => x.dias_promedio);
  const tardio = datos.map((x) => x.porcentaje_tardio);

  graficos.entrega = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Días promedio de entrega",
          data: dias,
          backgroundColor: "#22304C",
        },
        {
          label: "% entregas tardías",
          data: tardio,
          type: "line",
          borderColor: "#B4552F",
          backgroundColor: "rgba(180, 85, 47, 0.1)",
          fill: false,
          tension: 0.3,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: "Días promedio" },
        },
        y1: {
          position: "right",
          beginAtZero: true,
          max: 100,
          title: { display: true, text: "% tardías" },
          ticks: { callback: (v) => v + "%" },
        },
      },
      plugins: {
        legend: { position: "bottom", labels: { font: { size: 11 } } },
      },
    },
  });

  const promedioDias = datos.reduce((s, x) => s + (x.dias_promedio || 0), 0) / datos.length;
  document.getElementById("frase-p5").textContent =
    "El tiempo promedio de entrega es de " + promedioDias.toFixed(1) + " días.";
}

// -------- Pregunta 6: satisfacción --------

function dibujarSatisfaccion(datos) {
  const ctx = document.getElementById("grafico-satisfaccion").getContext("2d");
  const dist = datos.distribucion || {};
  const labels = ["1", "2", "3", "4", "5"];
  const valores = [dist["1"] || 0, dist["2"] || 0, dist["3"] || 0, dist["4"] || 0, dist["5"] || 0];

  graficos.satisfaccion = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Calificaciones",
          data: valores,
          backgroundColor: ["#B4552F", "#8A97A8", "#5C6B85", "#2E7D5B", "#2E7D5B"],
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { stepSize: 1 } },
      },
    },
  });

  document.getElementById("val-calif-tiempo").textContent =
    datos.promedio_a_tiempo !== null ? datos.promedio_a_tiempo.toFixed(1) : "-";
  document.getElementById("val-calif-tardia").textContent =
    datos.promedio_tardia !== null ? datos.promedio_tardia.toFixed(1) : "-";

  const totalCalif = valores.reduce((s, v) => s + v, 0);
  const topCalif = valores.indexOf(Math.max(...valores)) + 1;
  document.getElementById("frase-p6").textContent =
    "La calificación más frecuente es " + topCalif + " estrellas (" + (totalCalif > 0 ? ((Math.max(...valores) / totalCalif) * 100).toFixed(1) : 0) + "% de los casos).";
}

// -------- Pregunta 7: vendedores --------

function dibujarVendedores(datos) {
  const tbody = document.getElementById("tbody-vendedores");
  tbody.innerHTML = "";

  datos.forEach((v, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML =
      "<td>" + (i + 1) + "</td>" +
      "<td>" + (v.id_vendedor ? v.id_vendedor.substring(0, 8) : "-") + "</td>" +
      "<td>" + (v.ciudad || "-") + "</td>" +
      "<td>" + (v.estado || "-") + "</td>" +
      "<td>" + formatearMoneda(v.ventas) + "</td>" +
      "<td>" + formatearNumero(v.pedidos) + "</td>";
    tbody.appendChild(tr);
  });

  const top = datos[0];
  if (top) {
    document.getElementById("frase-p7").textContent =
      top.ciudad + " (" + top.estado + ") concentra las ventas más altas entre vendedores: " + formatearMoneda(top.ventas) + ".";
  }
}

// -------- Renderizado principal --------

function renderizarTodo(d) {
  if (!d) return;

  formatearIndicadores(d.indicadores);
  dibujarVentasMes(d.ventas_por_mes || []);
  dibujarCategorias(d.categorias || []);
  dibujarEstados(d.estados || []);
  dibujarPagos(d.pagos || []);
  dibujarEntrega(d.entrega_por_mes || []);
  dibujarSatisfaccion(d.satisfaccion || {});
  dibujarVendedores(d.vendedores || []);

  const fecha = new Date().toLocaleDateString("es-CO", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
  document.getElementById("pie-fecha").textContent = "Consulta: " + fecha;
}

// -------- Inicialización --------

document.addEventListener("DOMContentLoaded", () => {
  cargarFiltros().then(() => {
    cargarDatos();
  });

  selectAnio.addEventListener("change", cargarDatos);
  selectEstado.addEventListener("change", cargarDatos);
  btnLimpiar.addEventListener("click", () => {
    selectAnio.value = "todos";
    selectEstado.value = "todos";
    cargarDatos();
  });
});
