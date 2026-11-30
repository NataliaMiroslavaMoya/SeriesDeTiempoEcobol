
/* =========================================================
   ECOBOL - MAPA AMBIENTAL Y ANÁLISIS TEMPORAL
   Fuente: GeoJSON de alertas ambientales
   ========================================================= */

let leafletMap = null;
let geoLayer = null;
let geoData = null;

let chartMensual = null;
let chartAreas = null;
let chartSuperficie = null;

let periodoSeleccionado = "todos";
let areaSeleccionada = "todos";


/* =========================================================
   1. FUNCIONES AUXILIARES
   ========================================================= */

function textoSeguro(valor) {
    return String(valor ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function numero(valor) {
    return Number(valor || 0).toLocaleString("es-BO", {
        maximumFractionDigits: 2
    });
}

function obtenerPropiedad(feature, nombres) {
    const p = feature.properties || {};

    for (const nombre of nombres) {
        if (p[nombre] !== undefined && p[nombre] !== null && p[nombre] !== "") {
            return p[nombre];
        }
    }

    return null;
}

function obtenerPeriodo(feature) {
    const valor = obtenerPropiedad(feature, ["periodo", "datadetec"]);

    if (!valor) return "Sin fecha";

    const texto = String(valor);

    // Formato YYYY-MM o YYYY-MM-DD
    const coincidencia = texto.match(/^(\d{4})[-/](\d{1,2})/);

    if (coincidencia) {
        return `${coincidencia[1]}-${coincidencia[2].padStart(2, "0")}`;
    }

    return texto;
}

function obtenerArea(feature) {
    return obtenerPropiedad(feature, ["area_protegida"]) || "Sin área identificada";
}

function obtenerDepartamento(feature) {
    return obtenerPropiedad(feature, ["department", "departamento"]) || "No identificado";
}

function obtenerSuperficie(feature) {
    const valor = obtenerPropiedad(feature, ["areaha", "superficie_alertas_ha"]);
    const resultado = Number(valor);
    return Number.isFinite(resultado) ? resultado : 0;
}

function obtenerAlertas(feature) {
    const valor = obtenerPropiedad(feature, ["cantidad_alertas"]);
    const resultado = Number(valor);

    // Cada elemento GeoJSON representa un registro si no existe cantidad_alertas.
    return Number.isFinite(resultado) && resultado > 0 ? resultado : 1;
}


/* =========================================================
   2. FILTRADO DE DATOS
   ========================================================= */

function obtenerDatosFiltrados() {
    if (!geoData || !Array.isArray(geoData.features)) return [];

    return geoData.features.filter(feature => {
        const coincidePeriodo =
            periodoSeleccionado === "todos" ||
            obtenerPeriodo(feature) === periodoSeleccionado;

        const coincideArea =
            areaSeleccionada === "todos" ||
            obtenerArea(feature) === areaSeleccionada;

        return coincidePeriodo && coincideArea;
    });
}


/* =========================================================
   3. INDICADORES GENERALES
   ========================================================= */

function actualizarIndicadores(datos) {
    const total = datos.reduce((suma, f) => suma + obtenerAlertas(f), 0);

    const superficie = datos.reduce(
        (suma, f) => suma + obtenerSuperficie(f), 0
    );

    const departamentos = new Set(datos.map(obtenerDepartamento));
    const areas = new Set(datos.map(obtenerArea));

    document.getElementById("map-count").textContent =
        `${numero(datos.length)} elementos geográficos visibles`;

    document.getElementById("map-summary").innerHTML = `
        <div class="metric map-metric">
            <label>Alertas representadas</label>
            <strong>${numero(total)}</strong>
            <small>Registros según el filtro actual</small>
        </div>

        <div class="metric map-metric">
            <label>Superficie registrada</label>
            <strong>${numero(superficie)} ha</strong>
            <small>Suma de la superficie del GeoJSON</small>
        </div>

        <div class="metric map-metric">
            <label>Áreas protegidas</label>
            <strong>${numero(areas.size)}</strong>
            <small>Con registros en la selección</small>
        </div>

        <div class="metric map-metric">
            <label>Departamentos</label>
            <strong>${numero(departamentos.size)}</strong>
            <small>Con registros en la selección</small>
        </div>
    `;
}


/* =========================================================
   4. FILTROS
   ========================================================= */

function prepararFiltros() {
    const periodos = [...new Set(geoData.features.map(obtenerPeriodo))]
        .filter(p => p !== "Sin fecha")
        .sort();

    const areas = [...new Set(geoData.features.map(obtenerArea))]
        .sort((a, b) => a.localeCompare(b, "es"));

    const filtroPeriodo = document.getElementById("filtro-periodo");
    const filtroArea = document.getElementById("filtro-area");

    filtroPeriodo.innerHTML = `
        <option value="todos">Todos los periodos</option>
        ${periodos.map(p => `<option value="${textoSeguro(p)}">${textoSeguro(p)}</option>`).join("")}
    `;

    filtroArea.innerHTML = `
        <option value="todos">Todas las áreas protegidas</option>
        ${areas.map(a => `<option value="${textoSeguro(a)}">${textoSeguro(a)}</option>`).join("")}
    `;

    filtroPeriodo.addEventListener("change", () => {
        periodoSeleccionado = filtroPeriodo.value;
        actualizarVista();
    });

    filtroArea.addEventListener("change", () => {
        areaSeleccionada = filtroArea.value;
        actualizarVista();
    });

    document.getElementById("limpiar-filtros").addEventListener("click", () => {
        periodoSeleccionado = "todos";
        areaSeleccionada = "todos";
        filtroPeriodo.value = "todos";
        filtroArea.value = "todos";
        actualizarVista();
    });
}


/* =========================================================
   5. MAPA LEAFLET
   ========================================================= */

function inicializarMapa() {
    if (!window.L) {
        throw new Error("Leaflet no se ha cargado correctamente.");
    }

    if (leafletMap) return;

    leafletMap = L.map("map", {
        zoomControl: true,
        scrollWheelZoom: true
    }).setView([-16.5, -64.7], 5);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 18
    }).addTo(leafletMap);
}


function dibujarMapa(datos) {
    if (geoLayer) {
        leafletMap.removeLayer(geoLayer);
    }

    const geoFiltrado = {
        type: "FeatureCollection",
        features: datos
    };

    geoLayer = L.geoJSON(geoFiltrado, {
        style: () => ({
            color: "#176b45",
            weight: 1.5,
            opacity: 0.9,
            fillColor: "#36a66d",
            fillOpacity: 0.38
        }),

        pointToLayer: (feature, latlng) => {
            return L.circleMarker(latlng, {
                radius: 6,
                color: "#145b3b",
                weight: 1.5,
                fillColor: "#42b883",
                fillOpacity: 0.85
            });
        },

        onEachFeature: (feature, layer) => {
            const p = feature.properties || {};

            const filas = [
                ["Área protegida", obtenerArea(feature)],
                ["Departamento", obtenerDepartamento(feature)],
                ["Municipio", p.municipali],
                ["Periodo", obtenerPeriodo(feature)],
                ["Fecha de detección", p.datadetec],
                ["Superficie", p.areaha != null ? `${numero(p.areaha)} ha` : null],
                ["Fuente", p.fonte],
                ["Código de alerta", p.codealerta]
            ].filter(([k, v]) => v !== undefined && v !== null && v !== "");

            const contenido = `
                <div class="map-popup">
                    <h4>🌿 Información de alerta</h4>
                    ${filas.map(([k, v]) => `
                        <div>
                            <b>${textoSeguro(k)}:</b>
                            ${textoSeguro(v)}
                        </div>
                    `).join("")}
                </div>
            `;

            layer.bindPopup(contenido);
        }
    }).addTo(leafletMap);

    if (geoLayer.getBounds().isValid()) {
        leafletMap.fitBounds(geoLayer.getBounds(), { padding: [25, 25] });
    }

    setTimeout(() => leafletMap.invalidateSize(), 200);
}


/* =========================================================
   6. PREPARAR DATOS PARA GRÁFICOS
   ========================================================= */

function agruparPor(datos, obtenerClave, obtenerValor) {
    const resultado = {};

    datos.forEach(f => {
        const clave = obtenerClave(f);
        resultado[clave] = (resultado[clave] || 0) + obtenerValor(f);
    });

    return resultado;
}


/* =========================================================
   7. GRÁFICO DE EVOLUCIÓN MENSUAL
   ========================================================= */

function dibujarGraficoMensual(datos) {
    const agrupado = agruparPor(
        datos,
        obtenerPeriodo,
        obtenerAlertas
    );

    const etiquetas = Object.keys(agrupado)
        .filter(p => p !== "Sin fecha")
        .sort();

    if (chartMensual) chartMensual.destroy();

    chartMensual = new Chart(document.getElementById("chart-mensual"), {
        type: "line",
        data: {
            labels: etiquetas,
            datasets: [{
                label: "Alertas registradas",
                data: etiquetas.map(p => agrupado[p]),
                borderColor: "#23875b",
                backgroundColor: "rgba(35,135,91,.14)",
                fill: true,
                tension: 0.35,
                pointRadius: 4,
                pointHoverRadius: 7,
                borderWidth: 3
            }]
        },
        options: opcionesGrafico("Cantidad de alertas")
    });

    const texto = etiquetas.length
        ? `Se muestran ${etiquetas.length} periodos. La línea permite identificar meses con mayor o menor cantidad de registros.`
        : "No existen fechas suficientes para construir la evolución mensual.";

    document.getElementById("explicacion-mensual").textContent = texto;
}


/* =========================================================
   8. GRÁFICO POR ÁREA PROTEGIDA
   ========================================================= */

function dibujarGraficoAreas(datos) {
    const agrupado = agruparPor(
        datos,
        obtenerArea,
        obtenerAlertas
    );

    const ordenados = Object.entries(agrupado)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);

    if (chartAreas) chartAreas.destroy();

    chartAreas = new Chart(document.getElementById("chart-areas"), {
        type: "bar",
        data: {
            labels: ordenados.map(x => x[0]),
            datasets: [{
                label: "Alertas",
                data: ordenados.map(x => x[1]),
                backgroundColor: [
                    "#23875b", "#39a879", "#62bd91", "#8acda9",
                    "#4e9ac2", "#7298d1", "#a28acb", "#d29b61",
                    "#d77b72", "#9ca9a2"
                ],
                borderRadius: 7
            }]
        },
        options: {
            ...opcionesGrafico("Cantidad de alertas"),
            indexAxis: "y"
        }
    });

    document.getElementById("explicacion-areas").textContent =
        ordenados.length
            ? "Se presentan las diez áreas con más registros dentro de la selección. Una cantidad mayor indica más alertas registradas, no necesariamente mayor daño ambiental confirmado."
            : "No hay áreas protegidas con registros para esta selección.";
}


/* =========================================================
   9. GRÁFICO DE SUPERFICIE
   ========================================================= */

function dibujarGraficoSuperficie(datos) {
    const agrupado = agruparPor(
        datos,
        obtenerPeriodo,
        obtenerSuperficie
    );

    const etiquetas = Object.keys(agrupado)
        .filter(p => p !== "Sin fecha")
        .sort();

    if (chartSuperficie) chartSuperficie.destroy();

    chartSuperficie = new Chart(document.getElementById("chart-superficie"), {
        type: "bar",
        data: {
            labels: etiquetas,
            datasets: [{
                label: "Superficie registrada (ha)",
                data: etiquetas.map(p => agrupado[p]),
                backgroundColor: "rgba(57,145,190,.78)",
                borderColor: "#287ca9",
                borderWidth: 1,
                borderRadius: 7
            }]
        },
        options: opcionesGrafico("Superficie (hectáreas)")
    });

    document.getElementById("explicacion-superficie").textContent =
        etiquetas.length
            ? "Este gráfico suma la superficie asociada a los registros de cada mes. Permite comparar la magnitud espacial registrada a través del tiempo."
            : "No hay periodos disponibles para calcular la superficie mensual.";
}


/* =========================================================
   10. CONFIGURACIÓN GENERAL DE CHART.JS
   ========================================================= */

function opcionesGrafico(tituloEje) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
            intersect: false,
            mode: "index"
        },
        plugins: {
            legend: {
                display: true,
                position: "bottom"
            },
            tooltip: {
                backgroundColor: "#183b2c",
                padding: 12,
                cornerRadius: 9
            }
        },
        scales: {
            y: {
                beginAtZero: true,
                title: {
                    display: true,
                    text: tituloEje
                },
                grid: {
                    color: "rgba(120,140,125,.13)"
                }
            },
            x: {
                grid: {
                    display: false
                }
            }
        }
    };
}


/* =========================================================
   11. ACTUALIZAR TODA LA PÁGINA
   ========================================================= */

function actualizarVista() {
    const datos = obtenerDatosFiltrados();

    actualizarIndicadores(datos);
    dibujarMapa(datos);
    dibujarGraficoMensual(datos);
    dibujarGraficoAreas(datos);
    dibujarGraficoSuperficie(datos);

    document.getElementById("estado").textContent =
        "Datos geográficos cargados";

    document.getElementById("status-dot").classList.add("online");
}


/* =========================================================
   12. CARGA PRINCIPAL
   ========================================================= */

async function loadMap() {
    const elementoMapa = document.getElementById("map");

    try {
        document.getElementById("estado").textContent = "Cargando información...";

        const geo = await apiEco("/mapa");

        if (
            !geo ||
            geo.type !== "FeatureCollection" ||
            !Array.isArray(geo.features)
        ) {
            throw new Error("La API no devolvió un GeoJSON FeatureCollection válido.");
        }

        geoData = geo;

        inicializarMapa();
        prepararFiltros();
        actualizarVista();

    } catch (error) {
        console.error("Error al cargar el mapa EcoBol:", error);

        elementoMapa.innerHTML = `
            <div class="error">
                <strong>No se pudo cargar el mapa.</strong>
                <p>${textoSeguro(error.message)}</p>
            </div>
        `;

        document.getElementById("estado").textContent = "Error al cargar";
        document.getElementById("map-count").textContent = "Sin información";
    }
}

document.addEventListener("DOMContentLoaded", loadMap);
