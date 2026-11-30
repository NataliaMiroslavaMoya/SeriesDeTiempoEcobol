/* =========================================
   ECOBOL - SERIES TEMPORALES
========================================= */

let chartAlertas = null;
let chartSuperficie = null;
let chartAnual = null;
let chartDistribucion = null;

let graficosComplementarios = [];
let datosHistoricos = null;
let datosDashboard = null;

const COLORES = {
    verde: "#16845a",
    azul: "#438bd0",
    morado: "#9173d5",
    naranja: "#e9a04c",
    turquesa: "#28a69a",
    rojo: "#df7777"
};


/* =========================================
   FUNCIONES GENERALES
========================================= */

function formatoNumero(valor, decimales = 0) {
    if (valor === null || valor === undefined || !Number.isFinite(Number(valor))) {
        return "Sin dato";
    }

    return Number(valor).toLocaleString("es-BO", {
        minimumFractionDigits: decimales,
        maximumFractionDigits: decimales
    });
}


function escaparHTML(valor) {
    return String(valor ?? "").replace(/[&<>"']/g, caracter => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[caracter]);
}


function obtenerElemento(id) {
    return document.getElementById(id);
}


function actualizarEstado(mensaje, conectado = true) {
    const estado = obtenerElemento("estado");
    const punto = obtenerElemento("status-dot");

    if (estado) estado.textContent = mensaje;

    if (punto) {
        punto.style.background = conectado ? "#25a56d" : "#d97777";
    }
}


async function obtenerJSON(url) {
    const respuesta = await fetch(url);

    if (!respuesta.ok) {
        throw new Error(`No se pudo cargar ${url}. Código ${respuesta.status}`);
    }

    return await respuesta.json();
}


/* =========================================
   OBTENER LA SERIE HISTÓRICA
========================================= */

function encontrarHistorico(objeto) {
    if (!objeto || typeof objeto !== "object") return null;

    if (
        objeto.historico &&
        Array.isArray(objeto.historico.periodos)
    ) {
        return objeto.historico;
    }

    if (
        Array.isArray(objeto.periodos) &&
        Array.isArray(objeto.cantidad_alertas)
    ) {
        return objeto;
    }

    for (const valor of Object.values(objeto)) {
        if (valor && typeof valor === "object") {
            const encontrado = encontrarHistorico(valor);
            if (encontrado) return encontrado;
        }
    }

    return null;
}


function convertirHistorico(historico) {
    if (!historico || !Array.isArray(historico.periodos)) {
        return [];
    }

    return historico.periodos.map((periodo, indice) => ({
        periodo,
        cantidad_alertas: historico.cantidad_alertas?.[indice] ?? null,
        superficie_alertas_ha: historico.superficie_alertas_ha?.[indice] ?? null
    }));
}


function obtenerObservados(filas, campo) {
    return filas
        .map(fila => fila[campo])
        .filter(valor =>
            valor !== null &&
            valor !== undefined &&
            Number.isFinite(Number(valor))
        )
        .map(Number);
}


function suma(valores) {
    return valores.reduce((acumulado, valor) => acumulado + valor, 0);
}


function calcularMediana(valores) {
    if (!valores.length) return null;

    const ordenados = [...valores].sort((a, b) => a - b);
    const mitad = Math.floor(ordenados.length / 2);

    if (ordenados.length % 2 === 0) {
        return (ordenados[mitad - 1] + ordenados[mitad]) / 2;
    }

    return ordenados[mitad];
}


/* =========================================
   INDICADORES
========================================= */

function cargarIndicadores(datos) {
    const alertas = obtenerObservados(datos, "cantidad_alertas");
    const superficies = obtenerObservados(datos, "superficie_alertas_ha");

    const totalAlertas = suma(alertas);
    const totalSuperficie = suma(superficies);

    const promedio = alertas.length
        ? totalAlertas / alertas.length
        : null;

    const estadisticas = datosHistoricos?.estadisticas || {};

    const media = estadisticas.alertas?.promedio ?? promedio;
    const mediana = estadisticas.alertas?.mediana ?? calcularMediana(alertas);
    const maximo = estadisticas.alertas?.maximo ?? Math.max(...alertas);
    const desviacion = estadisticas.alertas?.desviacion ?? null;

    obtenerElemento("total-alertas").textContent =
        formatoNumero(totalAlertas);

    obtenerElemento("total-superficie").textContent =
        formatoNumero(totalSuperficie, 2) + " ha";

    obtenerElemento("promedio-alertas").textContent =
        formatoNumero(promedio, 2);

    obtenerElemento("meses-observados").textContent =
        `${alertas.length} / ${datos.length}`;

    obtenerElemento("media-alertas").textContent =
        formatoNumero(media, 2);

    obtenerElemento("mediana-alertas").textContent =
        formatoNumero(mediana, 2);

    obtenerElemento("maximo-alertas").textContent =
        formatoNumero(maximo);

    obtenerElemento("desviacion-alertas").textContent =
        formatoNumero(desviacion, 2);

    construirInterpretacion(datos, alertas, superficies);
}


function construirInterpretacion(datos, alertas, superficies) {
    const texto = obtenerElemento("interpretacion");
    const titulo = obtenerElemento("titulo-interpretacion");

    if (!alertas.length) {
        titulo.textContent = "No hay observaciones suficientes";
        texto.textContent =
            "No se encontraron valores disponibles para realizar una interpretación estadística.";
        return;
    }

    const maximo = Math.max(...alertas);
    const minimo = Math.min(...alertas);

    const posicionMaximo = datos.findIndex(
        fila => Number(fila.cantidad_alertas) === maximo
    );

    const periodoMaximo = datos[posicionMaximo]?.periodo || "No identificado";

    const promedio = suma(alertas) / alertas.length;

    const mesesSinDato = datos.length - alertas.length;

    titulo.textContent = "Comportamiento observado de la serie";

    texto.textContent =
        `Se analizaron ${alertas.length} meses con observaciones de un total de ` +
        `${datos.length} periodos disponibles. El promedio fue de ` +
        `${formatoNumero(promedio, 2)} alertas mensuales. El valor máximo fue de ` +
        `${formatoNumero(maximo)} alertas en ${periodoMaximo}, mientras que el ` +
        `mínimo observado fue de ${formatoNumero(minimo)}. ` +
        `Además, ${mesesSinDato} periodos no cuentan con observaciones. ` +
        `Por este motivo, los resultados deben interpretarse considerando la ` +
        `cobertura de los datos y no suponiendo que los meses ausentes tuvieron cero alertas.`;
}


/* =========================================
   CONFIGURACIÓN DE GRÁFICOS
========================================= */

function opcionesLinea() {
    return {
        responsive: true,
        maintainAspectRatio: false,

        interaction: {
            mode: "index",
            intersect: false
        },

        plugins: {
            legend: {
                position: "top",
                align: "end",
                labels: {
                    usePointStyle: true,
                    boxWidth: 8,
                    padding: 18,
                    font: {
                        size: 11
                    }
                }
            },

            tooltip: {
                backgroundColor: "#183d32",
                padding: 12,
                cornerRadius: 9
            }
        },

        scales: {
            x: {
                grid: {
                    display: false
                },

                ticks: {
                    maxTicksLimit: 13,
                    color: "#71827c",
                    font: {
                        size: 10
                    }
                }
            },

            y: {
                beginAtZero: true,

                grid: {
                    color: "rgba(100,130,110,.12)"
                },

                ticks: {
                    color: "#71827c",
                    font: {
                        size: 10
                    }
                }
            }
        }
    };
}


function crearLinea(id, etiquetas, valores, nombre, color) {
    const canvas = obtenerElemento(id);

    if (!canvas) return null;

    return new Chart(canvas, {
        type: "line",

        data: {
            labels: etiquetas,

            datasets: [{
                label: nombre,
                data: valores,

                borderColor: color,
                backgroundColor: color + "20",

                borderWidth: 2.7,
                tension: .28,
                fill: true,

                spanGaps: false,

                pointRadius: 3,
                pointHoverRadius: 7,
                pointBackgroundColor: color
            }]
        },

        options: opcionesLinea()
    });
}


/* =========================================
   GRÁFICO DE ALERTAS Y SUPERFICIE
========================================= */

function cargarGraficosPrincipales(datos) {
    const etiquetas = datos.map(fila => fila.periodo);

    const alertas = datos.map(fila =>
        fila.cantidad_alertas === null
            ? null
            : Number(fila.cantidad_alertas)
    );

    const superficies = datos.map(fila =>
        fila.superficie_alertas_ha === null
            ? null
            : Number(fila.superficie_alertas_ha)
    );

    if (chartAlertas) chartAlertas.destroy();
    if (chartSuperficie) chartSuperficie.destroy();

    chartAlertas = crearLinea(
        "chart-alertas",
        etiquetas,
        alertas,
        "Cantidad de alertas",
        COLORES.verde
    );

    chartSuperficie = crearLinea(
        "chart-superficie",
        etiquetas,
        superficies,
        "Superficie registrada (ha)",
        COLORES.azul
    );
}


/* =========================================
   COMPARACIÓN POR AÑO
========================================= */

function cargarGraficoAnual(datos) {
    const canvas = obtenerElemento("chart-anual");
    if (!canvas) return;

    if (chartAnual) chartAnual.destroy();

    const meses = [
        "Ene", "Feb", "Mar", "Abr", "May", "Jun",
        "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"
    ];

    const anios = [...new Set(
        datos.map(fila => String(fila.periodo).substring(0, 4))
    )];

    const colores = [
        COLORES.verde,
        COLORES.azul,
        COLORES.morado,
        COLORES.naranja
    ];

    const datasets = anios.map((anio, indice) => {
        const valores = meses.map((mes, numeroMes) => {
            const periodo = `${anio}-${String(numeroMes + 1).padStart(2, "0")}`;

            const fila = datos.find(item => item.periodo === periodo);

            return fila?.cantidad_alertas ?? null;
        });

        return {
            label: anio,
            data: valores,
            borderColor: colores[indice % colores.length],
            backgroundColor: colores[indice % colores.length] + "18",
            borderWidth: 2,
            tension: .25,
            spanGaps: false
        };
    });

    chartAnual = new Chart(canvas, {
        type: "line",

        data: {
            labels: meses,
            datasets
        },

        options: opcionesLinea()
    });
}


/* =========================================
   DISTRIBUCIÓN DE ALERTAS
========================================= */

function cargarDistribucion(datos) {
    const canvas = obtenerElemento("chart-distribucion");
    if (!canvas) return;

    if (chartDistribucion) chartDistribucion.destroy();

    const valores = obtenerObservados(datos, "cantidad_alertas");

    const rangos = [
        { nombre: "0 a 99", minimo: 0, maximo: 99 },
        { nombre: "100 a 499", minimo: 100, maximo: 499 },
        { nombre: "500 a 999", minimo: 500, maximo: 999 },
        { nombre: "1000 o más", minimo: 1000, maximo: Infinity }
    ];

    const frecuencias = rangos.map(rango =>
        valores.filter(valor =>
            valor >= rango.minimo && valor <= rango.maximo
        ).length
    );

    chartDistribucion = new Chart(canvas, {
        type: "bar",

        data: {
            labels: rangos.map(rango => rango.nombre),

            datasets: [{
                label: "Meses registrados",
                data: frecuencias,

                backgroundColor: [
                    "#65b88c",
                    "#579bd0",
                    "#957bd1",
                    "#e9a04c"
                ],

                borderRadius: 9,
                maxBarThickness: 55
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    },
                    grid: {
                        color: "rgba(100,130,110,.12)"
                    }
                }
            }
        }
    });
}


/* =========================================
   TABLA HISTÓRICA
========================================= */

function cargarTabla(datos) {
    const contenedor = obtenerElemento("tabla-series");

    if (!datos.length) {
        contenedor.innerHTML =
            '<div class="empty">No hay registros para mostrar.</div>';
        return;
    }

    const filas = datos.map(fila => `
        <tr>
            <td>${escaparHTML(fila.periodo)}</td>

            <td>
                ${
                    fila.cantidad_alertas === null
                        ? '<span class="missing-value">Sin dato</span>'
                        : formatoNumero(fila.cantidad_alertas)
                }
            </td>

            <td>
                ${
                    fila.superficie_alertas_ha === null
                        ? '<span class="missing-value">Sin dato</span>'
                        : formatoNumero(fila.superficie_alertas_ha, 2)
                }
            </td>
        </tr>
    `).join("");

    contenedor.innerHTML = `
        <table>
            <thead>
                <tr>
                    <th>Periodo</th>
                    <th>Cantidad de alertas</th>
                    <th>Superficie (ha)</th>
                </tr>
            </thead>

            <tbody>
                ${filas}
            </tbody>
        </table>
    `;
}


/* =========================================
   BUSCAR DATASETS COMPLEMENTARIOS
========================================= */

function encontrarArrays(objeto, ruta = "dashboard", encontrados = []) {
    if (!objeto || typeof objeto !== "object") return encontrados;

    if (Array.isArray(objeto)) {
        if (
            objeto.length > 0 &&
            objeto.some(fila =>
                fila &&
                typeof fila === "object" &&
                !Array.isArray(fila)
            )
        ) {
            encontrados.push({
                nombre: ruta,
                filas: objeto
            });
        }

        return encontrados;
    }

    for (const [clave, valor] of Object.entries(objeto)) {
        if (valor && typeof valor === "object") {
            encontrarArrays(valor, `${ruta}.${clave}`, encontrados);
        }
    }

    return encontrados;
}


function obtenerCampoPeriodo(fila) {
    const posibles = [
        "periodo",
        "fecha",
        "mes",
        "fecha_deteccion",
        "datadetec",
        "period"
    ];

    return posibles.find(campo =>
        Object.prototype.hasOwnProperty.call(fila, campo)
    );
}


function obtenerCamposNumericos(filas) {
    if (!filas.length) return [];

    const campos = new Set();

    filas.forEach(fila => {
        Object.entries(fila).forEach(([clave, valor]) => {
            if (
                typeof valor === "number" &&
                Number.isFinite(valor)
            ) {
                campos.add(clave);
            }
        });
    });

    return [...campos];
}


function nombreAmigable(texto) {
    const ultimo = String(texto).split(".").pop();

    const nombres = {
        fuentes: "Análisis por fuente",
        areas: "Análisis por área protegida",
        departamentos: "Análisis por departamento",
        disponibilidad: "Disponibilidad de datos",
        conteos_fuentes: "Conteo por fuente",
        series: "Dataset complementario",
        historico: "Serie histórica"
    };

    return nombres[ultimo] ||
        ultimo.replaceAll("_", " ").replace(/\b\w/g, letra => letra.toUpperCase());
}


function describirDataset(nombre, filas) {
    const texto = nombre.toLowerCase();

    if (texto.includes("fuente")) {
        return "Registros organizados según la fuente de información ambiental.";
    }

    if (texto.includes("departamento")) {
        return "Información agrupada por departamento, de acuerdo con los registros disponibles.";
    }

    if (texto.includes("area")) {
        return "Datos relacionados con las áreas protegidas incluidas en el conjunto de información.";
    }

    if (texto.includes("disponibilidad")) {
        return "Permite revisar la cobertura y disponibilidad de observaciones.";
    }

    return `Conjunto complementario con ${filas.length} registros disponibles.`;
}


function prepararDataset(filas) {
    if (!Array.isArray(filas) || !filas.length) return null;

    const filasValidas = filas.filter(fila =>
        fila && typeof fila === "object" && !Array.isArray(fila)
    );

    if (!filasValidas.length) return null;

    const campoPeriodo = obtenerCampoPeriodo(filasValidas[0]);
    const camposNumericos = obtenerCamposNumericos(filasValidas);

    if (!camposNumericos.length) return null;

    return {
        filas: filasValidas,
        campoPeriodo,
        camposNumericos
    };
}


function destruirGraficosComplementarios() {
    graficosComplementarios.forEach(grafico => {
        if (grafico) grafico.destroy();
    });

    graficosComplementarios = [];
}


function cargarDatasetsComplementarios(dashboard) {
    const contenedor = obtenerElemento("datasets-grid");

    destruirGraficosComplementarios();

    const arrays = encontrarArrays(dashboard);

    const seleccionados = [];
    const nombresVistos = new Set();

    for (const elemento of arrays) {
        const preparado = prepararDataset(elemento.filas);

        if (!preparado) continue;

        const nombre = elemento.nombre.toLowerCase();

        // No repetir la serie histórica principal.
        if (
            nombre.includes("historico") &&
            preparado.camposNumericos.includes("cantidad_alertas")
        ) {
            continue;
        }

        const clave = nombre + "|" + preparado.filas.length;

        if (nombresVistos.has(clave)) continue;

        nombresVistos.add(clave);

        seleccionados.push({
            nombre: elemento.nombre,
            ...preparado
        });
    }

    if (!seleccionados.length) {
        contenedor.innerHTML = `
            <div class="empty-dataset">
                <strong>No se encontraron datasets complementarios en la respuesta.</strong>
                <p>
                    La serie nacional sí está disponible. Para visualizar los conjuntos
                    por fuente, departamento y área protegida, la API debe incluir
                    esos registros en su respuesta.
                </p>
            </div>
        `;
        return;
    }

    contenedor.innerHTML = "";

    seleccionados.forEach((dataset, indice) => {
        const id = `dataset-chart-${indice}`;

        const campo = dataset.camposNumericos.find(nombre =>
            /alert|superficie|area|cantidad|total|ha|conteo/i.test(nombre)
        ) || dataset.camposNumericos[0];

        const campoPeriodo = dataset.campoPeriodo;

        const etiquetas = dataset.filas.map((fila, i) =>
            campoPeriodo
                ? String(fila[campoPeriodo] ?? `Registro ${i + 1}`)
                : `Registro ${i + 1}`
        );

        const valores = dataset.filas.map(fila => {
            const valor = fila[campo];

            return valor === null || valor === undefined
                ? null
                : Number(valor);
        });

        const tarjeta = document.createElement("article");
        tarjeta.className = "dataset-card";

        tarjeta.innerHTML = `
            <h3>📁 ${escaparHTML(nombreAmigable(dataset.nombre))}</h3>

            <p>${escaparHTML(describirDataset(dataset.nombre, dataset.filas))}</p>

            <div class="dataset-meta">
                <span>${dataset.filas.length} registros</span>
                <span>${escaparHTML(campo.replaceAll("_", " "))}</span>
            </div>

            <div class="dataset-chart">
                <canvas id="${id}"></canvas>
            </div>
        `;

        contenedor.appendChild(tarjeta);

        const canvas = obtenerElemento(id);

        const grafico = new Chart(canvas, {
            type: "bar",

            data: {
                labels: etiquetas,

                datasets: [{
                    label: campo.replaceAll("_", " "),
                    data: valores,

                    backgroundColor: [
                        "#16845a",
                        "#438bd0",
                        "#9173d5",
                        "#e9a04c",
                        "#28a69a"
                    ],

                    borderRadius: 7,
                    maxBarThickness: 45
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            label: contexto =>
                                `${contexto.dataset.label}: ${formatoNumero(contexto.raw, 2)}`
                        }
                    }
                },

                scales: {
                    x: {
                        grid: {
                            display: false
                        },

                        ticks: {
                            maxRotation: 45,
                            minRotation: 0,
                            font: {
                                size: 9
                            }
                        }
                    },

                    y: {
                        beginAtZero: true,

                        grid: {
                            color: "rgba(100,130,110,.12)"
                        }
                    }
                }
            }
        });

        graficosComplementarios.push(grafico);
    });
}


/* =========================================
   CARGAR ÁREAS PROTEGIDAS
========================================= */

async function cargarAreas() {
    const selector = obtenerElemento("area");

    try {
        const respuesta = await obtenerJSON("/api/analitica/areas");

        const areas = Array.isArray(respuesta.areas)
            ? respuesta.areas
            : Array.isArray(respuesta)
                ? respuesta
                : [];

        const seleccionAnterior = selector.value;

        areas.forEach(elemento => {
            const nombre = typeof elemento === "string"
                ? elemento
                : elemento.area_protegida || elemento.nombre;

            if (!nombre) return;

            const existe = [...selector.options].some(
                opcion => opcion.value === nombre
            );

            if (!existe) {
                const opcion = document.createElement("option");
                opcion.value = nombre;
                opcion.textContent = nombre;
                selector.appendChild(opcion);
            }
        });

        selector.value = seleccionAnterior || "Bolivia";

    } catch (error) {
        console.warn("No se pudieron cargar las áreas:", error.message);
    }
}


/* =========================================
   APLICAR FILTRO DE ÁREA
========================================= */

function filtrarPorArea(datos, seleccion) {
    if (seleccion === "Bolivia") return datos;

    const colecciones = encontrarArrays(datosDashboard || {});

    const coincidencias = [];

    colecciones.forEach(coleccion => {
        coleccion.filas.forEach(fila => {
            const nombreArea =
                fila.area_protegida ||
                fila.nombre_area ||
                fila.area ||
                "";

            const nombres = String(nombreArea)
                .split(",")
                .map(nombre => nombre.trim());

            if (nombres.includes(seleccion)) {
                coincidencias.push(fila);
            }
        });
    });

    const normalizados = coincidencias
        .filter(fila => fila.periodo)
        .map(fila => ({
            periodo: fila.periodo,
            cantidad_alertas: fila.cantidad_alertas ?? null,
            superficie_alertas_ha: fila.superficie_alertas_ha ?? null
        }));

    if (!normalizados.length) {
        return null;
    }

    return normalizados.sort((a, b) =>
        String(a.periodo).localeCompare(String(b.periodo))
    );
}


/* =========================================
   CARGA PRINCIPAL
========================================= */

async function cargarSeries() {
    const tabla = obtenerElemento("tabla-series");

    try {
        actualizarEstado("Cargando información...", true);

        const [serie, dashboard] = await Promise.all([
            obtenerJSON("/api/analitica/series"),
            obtenerJSON("/api/analitica/dashboard")
        ]);

        datosHistoricos = serie;
        datosDashboard = dashboard;

        const historico = encontrarHistorico(serie) ||
            encontrarHistorico(dashboard);

        if (!historico) {
            throw new Error(
                "No se encontró la estructura histórica con periodos y valores mensuales."
            );
        }

        const datos = convertirHistorico(historico);

        if (!datos.length) {
            throw new Error("La serie temporal no contiene registros.");
        }

        const seleccion = obtenerElemento("area").value;

        const datosFiltrados = seleccion === "Bolivia"
            ? datos
            : filtrarPorArea(datos, seleccion);

        if (!datosFiltrados) {
            tabla.innerHTML = `
                <div class="empty">
                    No se encontraron registros mensuales para esta área protegida
                    en los datos que entrega actualmente la API.
                    La serie nacional continúa disponible seleccionando Bolivia.
                </div>
            `;

            actualizarEstado("Información nacional disponible", true);
            return;
        }

        cargarIndicadores(datosFiltrados);
        cargarGraficosPrincipales(datosFiltrados);
        cargarGraficoAnual(datosFiltrados);
        cargarDistribucion(datosFiltrados);
        cargarTabla(datosFiltrados);

        cargarDatasetsComplementarios(dashboard);

        actualizarEstado("Datos actualizados", true);

    } catch (error) {
        console.error("Error al cargar series temporales:", error);

        actualizarEstado("Error al cargar datos", false);

        tabla.innerHTML = `
            <div class="error">
                ${escaparHTML(error.message)}
            </div>
        `;
    }
}


/* =========================================
   INICIALIZACIÓN
========================================= */

document.addEventListener("DOMContentLoaded", async () => {
    const boton = obtenerElemento("consultar");

    boton.addEventListener("click", cargarSeries);

    await cargarAreas();
    await cargarSeries();
});