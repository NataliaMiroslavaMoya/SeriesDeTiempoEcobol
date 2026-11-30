
"use strict";

// =====================================================
// ECOBOL - MODULO DE PREDICCIONES
// =====================================================

const API_PREDICCIONES = "/api/analitica/predicciones";
const API_SERIES = "/api/analitica/series";

let datosPrediccion = null;
let datosHistoricos = null;

let graficoAlertas = null;
let graficoSuperficie = null;
let graficoErrores = null;
let graficoIncertidumbre = null;


// =====================================================
// FORMATO DE NUMEROS
// =====================================================

function numero(valor, decimales = 0) {
    if (valor === null || valor === undefined || !Number.isFinite(Number(valor))) {
        return "—";
    }

    return Number(valor).toLocaleString("es-BO", {
        minimumFractionDigits: decimales,
        maximumFractionDigits: decimales
    });
}


function periodoBonito(periodo) {
    if (!periodo) return "Sin periodo";

    const partes = periodo.split("-");
    if (partes.length !== 2) return periodo;

    const fecha = new Date(
        Number(partes[0]),
        Number(partes[1]) - 1,
        1
    );

    return fecha.toLocaleDateString("es-BO", {
        month: "short",
        year: "numeric"
    });
}


// =====================================================
// ESTADO DE LA PAGINA
// =====================================================

function mostrarEstado(mensaje, tipo = "normal") {
    const elemento = document.getElementById("estadoPrediccion");

    if (!elemento) return;

    elemento.className = `prediction-status ${tipo}`;
    elemento.innerHTML = `
        <span class="status-dot"></span>
        <span>${mensaje}</span>
    `;
}


// =====================================================
// CARGAR JSON
// =====================================================

async function obtenerJSON(url) {
    const respuesta = await fetch(url, {
        cache: "no-store"
    });

    if (!respuesta.ok) {
        throw new Error(
            `No se pudo consultar ${url}. Código ${respuesta.status}`
        );
    }

    return await respuesta.json();
}


// =====================================================
// CARGAR INFORMACION
// =====================================================

async function cargarPredicciones() {
    mostrarEstado("Consultando resultados del modelo...");

    try {
        const resultados = await Promise.allSettled([
            obtenerJSON(API_PREDICCIONES),
            obtenerJSON(API_SERIES)
        ]);

        if (resultados[0].status !== "fulfilled") {
            throw resultados[0].reason;
        }

        datosPrediccion = resultados[0].value;

        datosHistoricos =
            resultados[1].status === "fulfilled"
                ? resultados[1].value
                : null;

        validarDatos();
        actualizarIndicadores();
        crearGraficos();
        actualizarTabla();

        mostrarEstado(
            "Resultados de predicción cargados correctamente.",
            "success"
        );

        document.getElementById("fechaGeneracion").textContent =
            `Generado: ${datosPrediccion.fecha_generacion || "Fecha no disponible"}`;

    } catch (error) {
        console.error("Error al cargar predicciones:", error);

        mostrarEstado(
            "No fue posible cargar los resultados. Revisa la API y el archivo JSON.",
            "error"
        );
    }
}


// =====================================================
// VALIDAR ESTRUCTURA
// =====================================================

function validarDatos() {
    if (!datosPrediccion || !Array.isArray(datosPrediccion.alertas)) {
        throw new Error("El JSON no contiene el arreglo alertas.");
    }

    if (!Array.isArray(datosPrediccion.superficie_ha)) {
        throw new Error("El JSON no contiene el arreglo superficie_ha.");
    }
}


// =====================================================
// OBTENER HISTORICOS
// =====================================================

function obtenerHistorico(tipo) {
    if (!datosHistoricos) return {
        periodos: [],
        valores: []
    };

    const historico = datosHistoricos.historico || {};

    if (tipo === "alertas") {
        return {
            periodos: historico.periodos || [],
            valores: historico.cantidad_alertas || []
        };
    }

    return {
        periodos: historico.periodos || [],
        valores: historico.superficie_alertas_ha || []
    };
}


// =====================================================
// INDICADORES PRINCIPALES
// =====================================================

function actualizarIndicadores() {
    const alertas = datosPrediccion.alertas || [];
    const superficie = datosPrediccion.superficie_ha || [];

    const promedioAlertas = alertas.length
        ? alertas.reduce((suma, item) => suma + Number(item.valor_estimado || 0), 0) / alertas.length
        : 0;

    const promedioSuperficie = superficie.length
        ? superficie.reduce((suma, item) => suma + Number(item.valor_estimado || 0), 0) / superficie.length
        : 0;

    document.getElementById("kpiModelo").textContent =
        datosPrediccion.metodo || "ARIMA";

    document.getElementById("kpiHorizonte").textContent =
        `${datosPrediccion.horizonte_meses || alertas.length} meses`;

    document.getElementById("kpiAlertas").textContent =
        numero(promedioAlertas);

    document.getElementById("kpiSuperficie").textContent =
        `${numero(promedioSuperficie, 2)} ha`;

    if (alertas.length) {
        document.getElementById("periodoDatos").textContent =
            `${alertas[0].periodo} a ${alertas[alertas.length - 1].periodo}`;
    }

    const evaluacion = datosPrediccion.evaluacion || {};
    const mapeAlertas = evaluacion.alertas?.MAPE;
    const mapeSuperficie = evaluacion.superficie_ha?.MAPE;

    const texto = `
        El modelo presenta un MAPE de ${numero(mapeAlertas, 2)} % para la cantidad
        de alertas y ${numero(mapeSuperficie, 2)} % para la superficie.
        Estos errores son elevados, por lo que las estimaciones deben considerarse
        exploratorias y no pronósticos precisos. Se recomienda actualizar los datos
        y comparar otros modelos antes de utilizar estas cifras para tomar decisiones.
    `;

    document.getElementById("textoAdvertencia").textContent = texto;
}


// =====================================================
// CONFIGURACION COMUN DE GRAFICOS
// =====================================================

function opcionesGrafico(tituloEjeY, formato = "numero") {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
            mode: "index",
            intersect: false
        },
        plugins: {
            legend: {
                display: false
            },
            tooltip: {
                backgroundColor: "#153C32",
                padding: 12,
                titleFont: {
                    family: "DM Sans",
                    weight: "bold"
                },
                bodyFont: {
                    family: "DM Sans"
                },
                callbacks: {
                    label: function(context) {
                        if (context.raw === null || context.raw === undefined) {
                            return "";
                        }

                        return `${context.dataset.label}: ${numero(context.raw, formato === "hectareas" ? 2 : 0)}${formato === "hectareas" ? " ha" : ""}`;
                    }
                }
            }
        },
        scales: {
            x: {
                grid: {
                    display: false
                },
                ticks: {
                    color: "#71847B",
                    maxRotation: 45,
                    minRotation: 0
                }
            },
            y: {
                beginAtZero: true,
                title: {
                    display: true,
                    text: tituloEjeY,
                    color: "#61766C"
                },
                grid: {
                    color: "rgba(100, 130, 115, 0.12)"
                },
                ticks: {
                    color: "#71847B"
                }
            }
        }
    };
}


// =====================================================
// CONSTRUIR SERIES HISTORICAS Y PREDICCIONES
// =====================================================

function construirSeries(tipo) {
    const predicciones = datosPrediccion[tipo] || [];
    const historico = obtenerHistorico(tipo);

    const periodos = [...historico.periodos];
    const historicos = [...historico.valores];

    const predPeriodos = predicciones.map(item => item.periodo);

    // Une los periodos históricos y futuros sin duplicarlos.
    predPeriodos.forEach(periodo => {
        if (!periodos.includes(periodo)) {
            periodos.push(periodo);
            historicos.push(null);
        }
    });

    const mapaPredicciones = new Map(
        predicciones.map(item => [item.periodo, item])
    );

    const obtenerLimite = campo => periodos.map(periodo => {
        const item = mapaPredicciones.get(periodo);
        return item ? Number(item[campo]) : null;
    });

    const estimaciones = periodos.map(periodo => {
        const item = mapaPredicciones.get(periodo);
        return item ? Number(item.valor_estimado) : null;
    });

    const historicoNumerico = historicos.map(valor =>
        valor === null || valor === undefined ? null : Number(valor)
    );

    return {
        periodos,
        etiquetas: periodos.map(periodoBonito),
        historicos: historicoNumerico,
        estimaciones,
        inferior80: obtenerLimite("limite_inferior_80"),
        superior80: obtenerLimite("limite_superior_80"),
        inferior95: obtenerLimite("limite_inferior_95"),
        superior95: obtenerLimite("limite_superior_95")
    };
}


// =====================================================
// GRAFICO PRINCIPAL CON INTERVALOS
// =====================================================

function crearGraficoPronostico(canvasId, tipo, tituloEje, formato) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    const series = construirSeries(tipo);

    const datasets = [
        {
            label: "Límite inferior 95 %",
            data: series.inferior95,
            borderWidth: 0,
            pointRadius: 0
        },
        {
            label: "Intervalo 95 %",
            data: series.superior95,
            borderWidth: 0,
            pointRadius: 0,
            backgroundColor: "rgba(129, 140, 248, 0.15)",
            fill: "-1"
        },
        {
            label: "Límite inferior 80 %",
            data: series.inferior80,
            borderWidth: 0,
            pointRadius: 0
        },
        {
            label: "Intervalo 80 %",
            data: series.superior80,
            borderWidth: 0,
            pointRadius: 0,
            backgroundColor: "rgba(45, 212, 191, 0.23)",
            fill: "-1"
        },
        {
            label: "Datos históricos",
            data: series.historicos,
            borderColor: "#16845B",
            backgroundColor: "#16845B",
            borderWidth: 3,
            pointRadius: 3,
            pointHoverRadius: 6,
            tension: 0.28,
            spanGaps: false
        },
        {
            label: "Pronóstico ARIMA",
            data: series.estimaciones,
            borderColor: "#E58A32",
            backgroundColor: "#E58A32",
            borderWidth: 3,
            borderDash: [8, 5],
            pointRadius: 5,
            pointHoverRadius: 7,
            tension: 0.2,
            spanGaps: false
        }
    ];

    return new Chart(canvas, {
        type: "line",
        data: {
            labels: series.etiquetas,
            datasets
        },
        options: opcionesGrafico(tituloEje, formato)
    });
}


// =====================================================
// GRAFICO DE ERRORES
// =====================================================

function crearGraficoErrores() {
    const canvas = document.getElementById("graficoErrores");
    if (!canvas) return;

    const evaluacion = datosPrediccion.evaluacion || {};
    const alertas = evaluacion.alertas || {};
    const superficie = evaluacion.superficie_ha || {};

    graficoErrores = new Chart(canvas, {
        type: "bar",
        data: {
            labels: ["RMSE", "MAE", "MAPE (%)"],
            datasets: [
                {
                    label: "Cantidad de alertas",
                    data: [
                        alertas.RMSE,
                        alertas.MAE,
                        alertas.MAPE
                    ],
                    backgroundColor: [
                        "#16845B",
                        "#20A78A",
                        "#65C9AD"
                    ],
                    borderRadius: 8
                },
                {
                    label: "Superficie (ha)",
                    data: [
                        superficie.RMSE,
                        superficie.MAE,
                        superficie.MAPE
                    ],
                    backgroundColor: [
                        "#3979CE",
                        "#5599E8",
                        "#8BB9F0"
                    ],
                    borderRadius: 8
                }
            ]
        },
        options: {
            ...opcionesGrafico("Valor de la métrica"),
            plugins: {
                ...opcionesGrafico("Valor de la métrica").plugins,
                legend: {
                    display: true,
                    position: "bottom"
                }
            }
        }
    });
}


// =====================================================
// GRAFICO DE INCERTIDUMBRE
// =====================================================

function crearGraficoIncertidumbre() {
    const canvas = document.getElementById("graficoIncertidumbre");
    if (!canvas) return;

    const alertas = datosPrediccion.alertas || [];

    const etiquetas = alertas.map(item => periodoBonito(item.periodo));

    const amplitud80 = alertas.map(item =>
        Number(item.limite_superior_80) - Number(item.limite_inferior_80)
    );

    const amplitud95 = alertas.map(item =>
        Number(item.limite_superior_95) - Number(item.limite_inferior_95)
    );

    graficoIncertidumbre = new Chart(canvas, {
        type: "line",
        data: {
            labels: etiquetas,
            datasets: [
                {
                    label: "Amplitud intervalo 80 %",
                    data: amplitud80,
                    borderColor: "#16A085",
                    backgroundColor: "rgba(22, 160, 133, 0.12)",
                    fill: true,
                    tension: 0.3
                },
                {
                    label: "Amplitud intervalo 95 %",
                    data: amplitud95,
                    borderColor: "#8B70D6",
                    backgroundColor: "rgba(139, 112, 214, 0.10)",
                    fill: true,
                    tension: 0.3
                }
            ]
        },
        options: {
            ...opcionesGrafico("Amplitud del intervalo"),
            plugins: {
                ...opcionesGrafico("Amplitud del intervalo").plugins,
                legend: {
                    display: true,
                    position: "bottom"
                }
            }
        }
    });
}


// =====================================================
// CREAR TODOS LOS GRAFICOS
// =====================================================

function crearGraficos() {
    [
        graficoAlertas,
        graficoSuperficie,
        graficoErrores,
        graficoIncertidumbre
    ].forEach(grafico => {
        if (grafico) grafico.destroy();
    });

    graficoAlertas = crearGraficoPronostico(
        "graficoAlertas",
        "alertas",
        "Cantidad de alertas",
        "numero"
    );

    graficoSuperficie = crearGraficoPronostico(
        "graficoSuperficie",
        "superficie_ha",
        "Superficie (ha)",
        "hectareas"
    );

    crearGraficoErrores();
    crearGraficoIncertidumbre();
}


// =====================================================
// TABLA DE PREDICCIONES
// =====================================================

function actualizarTabla() {
    const selector = document.getElementById("selectorTabla");
    const cuerpo = document.getElementById("tablaPredicciones");

    if (!selector || !cuerpo) return;

    const tipo = selector.value;
    const filas = datosPrediccion[tipo] || [];

    if (!filas.length) {
        cuerpo.innerHTML = `
            <tr><td colspan="6">No existen resultados para mostrar.</td></tr>
        `;
        return;
    }

    cuerpo.innerHTML = filas.map(item => `
        <tr>
            <td><strong>${periodoBonito(item.periodo)}</strong></td>
            <td class="prediction-value">${numero(item.valor_estimado, 2)}</td>
            <td>${numero(item.limite_inferior_80, 2)}</td>
            <td>${numero(item.limite_superior_80, 2)}</td>
            <td>${numero(item.limite_inferior_95, 2)}</td>
            <td>${numero(item.limite_superior_95, 2)}</td>
        </tr>
    `).join("");
}


// =====================================================
// EVENTOS
// =====================================================

document.addEventListener("DOMContentLoaded", () => {
    cargarPredicciones();

    document.getElementById("selectorTabla")
        ?.addEventListener("change", actualizarTabla);

    document.getElementById("btnActualizar")
        ?.addEventListener("click", cargarPredicciones);
});
