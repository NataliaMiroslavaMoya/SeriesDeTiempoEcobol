
const API = "/api/analitica";

let graficaResumen = null;


// =====================================================
// CONSULTAS A LA API
// =====================================================

async function consultarAPI(ruta) {

    const respuesta = await fetch(API + ruta);

    const datos = await respuesta.json();

    if (!respuesta.ok) {
        throw new Error(datos.error || "Error al consultar la API");
    }

    return datos;
}


// =====================================================
// BUSCAR LISTAS DE DATOS EN RESPUESTAS
// =====================================================

function buscarRegistros(objeto, profundidad = 0) {

    if (!objeto || profundidad > 6) {
        return null;
    }

    if (Array.isArray(objeto)) {

        if (
            objeto.length > 0 &&
            typeof objeto[0] === "object" &&
            objeto[0] !== null
        ) {
            const primero = objeto[0];

            if (
                primero.periodo !== undefined ||
                primero.fecha !== undefined
            ) {
                return objeto;
            }
        }

        return null;
    }

    if (typeof objeto === "object") {

        for (const valor of Object.values(objeto)) {

            const resultado = buscarRegistros(
                valor,
                profundidad + 1
            );

            if (resultado) {
                return resultado;
            }
        }
    }

    return null;
}


// =====================================================
// ACTUALIZAR ESTADO DEL SERVIDOR
// =====================================================

async function cargarEstado() {

    const texto = document.getElementById("estado");
    const punto = document.getElementById("status-dot");

    try {

        const datos = await consultarAPI("/estado");

        if (datos.estado === "correcto") {

            texto.textContent = "Servidor conectado";
            punto.className = "status-dot online";

        } else {

            texto.textContent = "Módulo con observaciones";
            punto.className = "status-dot";

        }

    } catch (error) {

        texto.textContent = "Servidor no disponible";
        punto.className = "status-dot offline";

        console.error("Error de conexión:", error);
    }
}


// =====================================================
// INDICADORES
// =====================================================

async function cargarIndicadores() {

    try {

        const [dashboard, predicciones, anomalias, sentimientos] =
            await Promise.all([
                consultarAPI("/dashboard"),
                consultarAPI("/predicciones"),
                consultarAPI("/anomalias"),
                consultarAPI("/sentimientos")
            ]);

        const registros = buscarRegistros(dashboard);

        document.getElementById("indicador-series").textContent =
            registros ? registros.length : "Disponible";

        const tienePredicciones =
            predicciones &&
            Object.keys(predicciones).length > 0;

        document.getElementById("indicador-predicciones").textContent =
            tienePredicciones ? "Activo" : "Sin datos";

        const listaAnomalias = anomalias.anomalias;

        document.getElementById("indicador-anomalias").textContent =
            Array.isArray(listaAnomalias)
                ? listaAnomalias.length
                : "Disponible";

        const cantidadSentimientos =
            buscarCantidad(sentimientos);

        document.getElementById("indicador-sentimientos").textContent =
            cantidadSentimientos !== null
                ? cantidadSentimientos
                : "Disponible";

    } catch (error) {

        console.error("No se pudieron cargar los indicadores:", error);
    }
}


// =====================================================
// BUSCAR CANTIDAD EN RESULTADOS
// =====================================================

function buscarCantidad(objeto, profundidad = 0) {

    if (!objeto || typeof objeto !== "object" || profundidad > 5) {
        return null;
    }

    const claves = [
        "total_comentarios",
        "cantidad_comentarios",
        "total",
        "total_registros",
        "cantidad"
    ];

    for (const clave of claves) {

        if (
            objeto[clave] !== undefined &&
            typeof objeto[clave] === "number"
        ) {
            return objeto[clave];
        }
    }

    for (const valor of Object.values(objeto)) {

        const resultado = buscarCantidad(
            valor,
            profundidad + 1
        );

        if (resultado !== null) {
            return resultado;
        }
    }

    return null;
}


// =====================================================
// LOCALIZAR SERIE NACIONAL
// =====================================================

function encontrarSerieBolivia(datos) {

    const posibles = [
        datos.bolivia,
        datos.series_bolivia,
        datos.serie_bolivia,
        datos.series?.bolivia,
        datos.series_temporales?.bolivia,
        datos.series?.historico
    ];

    for (const elemento of posibles) {

        if (Array.isArray(elemento)) {
            return elemento;
        }

        if (
            elemento &&
            Array.isArray(elemento.periodos)
        ) {

            return elemento.periodos.map((periodo, i) => ({
                periodo,
                cantidad_alertas:
                    elemento.cantidad_alertas?.[i] ?? null,
                superficie_alertas_ha:
                    elemento.superficie_alertas_ha?.[i] ?? null
            }));
        }
    }

    return buscarRegistros(datos);
}


// =====================================================
// GRÁFICA PRINCIPAL
// =====================================================

async function cargarGraficaResumen() {

    const mensaje = document.getElementById("mensaje-series");

    try {

        const datos = await consultarAPI("/dashboard");

        const registros = encontrarSerieBolivia(datos);

        if (!registros || registros.length === 0) {

            mensaje.textContent =
                "No se encontraron registros temporales para mostrar.";

            return;
        }

        const etiquetas = registros.map(registro =>
            registro.periodo ?? registro.fecha ?? "Sin periodo"
        );

        const valores = registros.map(registro => {

            const valor =
                registro.cantidad_alertas ??
                registro.total_alertas ??
                registro.alertas;

            return valor === null || valor === undefined
                ? null
                : Number(valor);
        });

        const canvas = document.getElementById("grafica-resumen");

        if (graficaResumen) {
            graficaResumen.destroy();
        }

        graficaResumen = new Chart(canvas, {

            type: "line",

            data: {
                labels: etiquetas,

                datasets: [{
                    label: "Cantidad de alertas",

                    data: valores,

                    borderColor: "#24734c",
                    backgroundColor: "rgba(36, 115, 76, 0.10)",

                    borderWidth: 2.5,

                    pointRadius: 3,
                    pointHoverRadius: 6,

                    pointBackgroundColor: "#24734c",

                    tension: 0.3,

                    fill: true,

                    spanGaps: false
                }]
            },

            options: {

                responsive: true,
                maintainAspectRatio: false,

                interaction: {
                    intersect: false,
                    mode: "index"
                },

                plugins: {

                    legend: {
                        display: true,
                        position: "top",
                        align: "end"
                    },

                    tooltip: {
                        backgroundColor: "#173f2d",
                        padding: 12,
                        displayColors: false
                    }
                },

                scales: {

                    x: {
                        grid: {
                            display: false
                        },

                        ticks: {
                            maxTicksLimit: 12,
                            color: "#87958b"
                        }
                    },

                    y: {
                        beginAtZero: true,

                        grid: {
                            color: "#edf1ed"
                        },

                        ticks: {
                            color: "#87958b"
                        },

                        title: {
                            display: true,
                            text: "Cantidad de alertas"
                        }
                    }
                }
            }
        });

        mensaje.textContent =
            "La gráfica representa los registros disponibles. Los periodos sin información se conservan como espacios vacíos.";

    } catch (error) {

        mensaje.textContent =
            "No fue posible cargar la gráfica: " + error.message;

        console.error(error);
    }
}


// =====================================================
// INICIALIZACIÓN
// =====================================================

document.addEventListener("DOMContentLoaded", async () => {

    await cargarEstado();

    await Promise.all([
        cargarIndicadores(),
        cargarGraficaResumen()
    ]);

});
