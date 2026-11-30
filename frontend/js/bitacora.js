const KEY = "ecobol_bitacora_v1";
const KEY_OCULTAS = "ecobol_bitacora_ocultas_v1";

/* ===== Actividades base del proyecto (siempre se muestran) ===== */
const BASE = [
  {fecha:"2026-11-02", categoria:"Documentación", actividad:"Definición del alcance y objetivo del proyecto EcoBol",
   detalle:"Se definió EcoBol como un sistema web de monitoreo y análisis de información ambiental de Bolivia, y se redactó el Capítulo I (introducción y antecedentes)."},
  {fecha:"2026-11-03", categoria:"Interfaz y desarrollo", actividad:"Estructura base del proyecto y entorno de desarrollo",
   detalle:"Se organizaron las carpetas backend (app.py, chatbot, scripts R) y frontend (páginas, CSS, JS, imágenes) y se configuró el servidor en Python."},
  {fecha:"2026-11-05", categoria:"Procesamiento de datos", actividad:"Recopilación de datos de alertas ambientales",
   detalle:"Se reunieron los datos de MapBiomas Alerta sobre cambios en la cobertura natural y se identificaron las variables de territorio y áreas protegidas."},
  {fecha:"2026-11-07", categoria:"Procesamiento de datos", actividad:"Limpieza y organización de los datos",
   detalle:"Se unificaron formatos de archivos, se depuraron registros incompletos y se prepararon las tablas para los módulos de análisis."},
  {fecha:"2026-11-09", categoria:"Series temporales", actividad:"Desarrollo del análisis de series de tiempo en R",
   detalle:"Se implementó el script series_tiempo.R para agrupar las alertas por periodo e identificar tendencias y comparaciones entre meses."},
  {fecha:"2026-11-11", categoria:"Series temporales", actividad:"Página de series temporales en la interfaz",
   detalle:"Se creó series.html con sus estilos (series.css) y lógica (series.js), conectando los resultados con gráficos en el navegador."},
  {fecha:"2026-11-13", categoria:"Predicciones", actividad:"Generación de predicciones de alertas ambientales",
   detalle:"Se construyó el modelo de predicción a partir de la serie temporal y se creó la página predicciones.html para visualizar los pronósticos."},
  {fecha:"2026-11-16", categoria:"Detección de anomalías", actividad:"Implementación de la detección de anomalías",
   detalle:"Se aplicaron técnicas estadísticas para reconocer comportamientos poco habituales en las alertas y se mostró el resultado en la página de anomalías."},
  {fecha:"2026-11-18", categoria:"Análisis de sentimientos", actividad:"Análisis de sentimientos de comentarios",
   detalle:"Se desarrolló sentimientos.R para clasificar comentarios como positivos, negativos o neutros, y se creó sentimientos.html con su script sentimientos.js."},
  {fecha:"2026-11-20", categoria:"Mapa ambiental", actividad:"Visualización geográfica de alertas en el mapa",
   detalle:"Se integró un mapa interactivo que ubica las alertas ambientales y las áreas protegidas de Bolivia."},
  {fecha:"2026-11-22", categoria:"Interfaz y desarrollo", actividad:"Unificación del diseño de la plataforma",
   detalle:"Se estandarizó la barra lateral, el encabezado y el pie de página con eco-base.css y paginas.css, y se compartió comun.js entre todas las páginas."},
  {fecha:"2026-11-24", categoria:"Interfaz y desarrollo", actividad:"Desarrollo del chatbot ambiental",
   detalle:"Se programó chatbot.py y se integró con app.py. Se creó la interfaz del chatbot (index.html, script.js, style.css) para consultas sobre información ambiental."},
  {fecha:"2026-11-26", categoria:"Interfaz y desarrollo", actividad:"Creación del módulo de bitácora de actividades",
   detalle:"Se desarrolló bitacora.html y bitacora.js con registro, listado, eliminación y exportación a CSV."},
  {fecha:"2026-11-28", categoria:"Interfaz y desarrollo", actividad:"Pruebas de integración entre módulos",
   detalle:"Se verificó la navegación entre las siete secciones, la conexión con el servidor y la correcta carga de datos y gráficos."},
  {fecha:"2026-11-29", categoria:"Documentación", actividad:"Redacción del informe y registro de actividades",
   detalle:"Se continuó la redacción del informe del proyecto y se registró el avance completo en la bitácora."}
].map((e, i) => ({ id: "base-" + (i + 1), ...e }));

/* ===== Utilidades ===== */
const escapar = (typeof esc === "function") ? esc : s =>
  String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function leer(clave) {
  try { return JSON.parse(localStorage.getItem(clave) || "[]"); } catch { return []; }
}
function guardar(clave, valor) { localStorage.setItem(clave, JSON.stringify(valor)); }

/* Entradas propias del usuario (se ignoran duplicados de la carga anterior por consola) */
function getPropias() {
  return leer(KEY).filter(e => !String(e.id).startsWith("seed-"));
}

/* Base visible + propias */
function getEntries() {
  const ocultas = leer(KEY_OCULTAS);
  const base = BASE.filter(e => !ocultas.includes(e.id));
  return [...base, ...getPropias()];
}

function eliminar(id) {
  if (id.startsWith("base-")) {
    const ocultas = leer(KEY_OCULTAS);
    if (!ocultas.includes(id)) ocultas.push(id);
    guardar(KEY_OCULTAS, ocultas);
  } else {
    guardar(KEY, getPropias().filter(e => e.id !== id));
  }
}

/* ===== Render ===== */
function renderEntries() {
  const entries = getEntries().sort((a, b) => b.fecha.localeCompare(a.fecha));
  const box = document.getElementById("lista-bitacora");
  if (!entries.length) {
    box.innerHTML = '<div class="empty">Todavía no hay actividades registradas.</div>';
    return;
  }
  box.innerHTML =
    '<div class="table-wrap"><table><thead><tr><th>Fecha</th><th>Categoría</th><th>Actividad</th><th>Descripción</th><th>Acción</th></tr></thead><tbody>' +
    entries.map(e =>
      `<tr><td>${escapar(e.fecha)}</td><td><span class="pill">${escapar(e.categoria)}</span></td><td>${escapar(e.actividad)}</td><td>${escapar(e.detalle || "—")}</td><td><button class="btn light" data-delete="${escapar(e.id)}">Eliminar</button></td></tr>`
    ).join("") +
    '</tbody></table></div>';
  box.querySelectorAll("[data-delete]").forEach(b =>
    b.addEventListener("click", () => { eliminar(b.dataset.delete); renderEntries(); })
  );
}

/* ===== Eventos ===== */
document.addEventListener("DOMContentLoaded", () => {
  const hoy = () => new Date().toISOString().slice(0, 10);
  const date = document.getElementById("fecha");
  date.value = hoy();

  document.getElementById("form-bitacora").addEventListener("submit", e => {
    e.preventDefault();
    const propias = getPropias();
    propias.push({
      id: String(Date.now()),
      fecha: date.value,
      categoria: document.getElementById("categoria").value,
      actividad: document.getElementById("actividad").value.trim(),
      detalle: document.getElementById("detalle").value.trim()
    });
    guardar(KEY, propias);
    e.target.reset();
    date.value = hoy();
    renderEntries();
  });

  document.getElementById("exportar").addEventListener("click", () => {
    const rows = getEntries().sort((a, b) => a.fecha.localeCompare(b.fecha));
    if (!rows.length) return alert("No hay actividades para exportar.");
    const cols = ["fecha", "categoria", "actividad", "detalle"];
    const csv = [
      cols.join(";"),
      ...rows.map(r => cols.map(k => `"${String(r[k] || "").replace(/"/g, '""')}"`).join(";"))
    ].join("\n");
    const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "bitacora_ecobol.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  });

  renderEntries();
});