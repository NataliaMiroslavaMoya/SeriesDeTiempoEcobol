
/* =====================================================
   ECOBOL - ANALISIS DE SENTIMIENTOS
===================================================== */

const coloresSentimientos = {
    positivo: "#20a477",
    negativo: "#e76f51",
    neutral: "#e9b949"
};

const graficosSentimientos = {};

function formatoNumero(valor) {
    return Number(valor || 0).toLocaleString("es-BO");
}

function escaparHTML(valor) {
    return String(valor ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function mostrarTexto(id, valor) {
    const elemento = document.getElementById(id);
    if (elemento) elemento.textContent = valor;
}

function cambiarEstado(texto, tipo) {
    mostrarTexto("estado", texto);

    const punto = document.getElementById("status-dot");
    if (punto) {
        punto.classList.remove("ok", "bad");
        if (tipo) punto.classList.add(tipo);
    }

    mostrarTexto("estado-sent", texto);
}

function destruirGrafico(id) {
    if (graficosSentimientos[id]) {
        graficosSentimientos[id].destroy();
        delete graficosSentimientos[id];
    }
}

function crearGrafico(id, configuracion) {
    const canvas = document.getElementById(id);

    if (!canvas || typeof Chart === "undefined") return;

    destruirGrafico(id);

    graficosSentimientos[id] = new Chart(canvas, configuracion);
}

function mostrarMensaje(contenedorId, mensaje) {
    const contenedor = document.getElementById(contenedorId);
    if (!contenedor) return;

    contenedor.innerHTML =
        `<div class="empty">${escaparHTML(mensaje)}</div>`;
}

// =====================================================
// 1. INDICADORES GENERALES
// =====================================================

function cargarIndicadores(datos) {
    const resumen = datos.resumen || [];
    const total = Number(datos.total_comentarios || 0);

    function buscar(nombre) {
        return resumen.find(x =>
            String(x.sentimiento || "").toLowerCase() === nombre
        ) || { cantidad: 0, porcentaje: 0 };
    }

    const positivo = buscar("positivo");
    const negativo = buscar("negativo");
    const neutral = buscar("neutral");

    mostrarTexto("total-comentarios", formatoNumero(total));

    mostrarTexto(
        "total-categorias",
        resumen.length
    );

    mostrarTexto(
        "estado-sent",
        "Procesamiento correcto"
    );

    mostrarTexto(
        "porcentaje-positivo",
        `${Number(positivo.porcentaje || 0).toFixed(1)}%`
    );

    mostrarTexto(
        "porcentaje-negativo",
        `${Number(negativo.porcentaje || 0).toFixed(1)}%`
    );

    mostrarTexto(
        "porcentaje-neutral",
        `${Number(neutral.porcentaje || 0).toFixed(1)}%`
    );

    mostrarTexto("cantidad-positivo", formatoNumero(positivo.cantidad));
    mostrarTexto("cantidad-negativo", formatoNumero(negativo.cantidad));
    mostrarTexto("cantidad-neutral", formatoNumero(neutral.cantidad));
}

// =====================================================
// 2. GRAFICO DE DISTRIBUCION
// =====================================================

function graficoDistribucion(datos) {
    const resumen = datos.resumen || [];

    if (!resumen.length) {
        mostrarMensaje(
            "resumen-sentimientos",
            "No hay categorías disponibles."
        );
        return;
    }

    crearGrafico("chart-sentimientos", {
        type: "doughnut",

        data: {
            labels: resumen.map(x =>
                String(x.sentimiento || "").toUpperCase()
            ),

            datasets: [{
                data: resumen.map(x => Number(x.cantidad || 0)),

                backgroundColor: resumen.map(x =>
                    coloresSentimientos[
                        String(x.sentimiento).toLowerCase()
                    ] || "#78909c"
                ),

                borderColor: "#ffffff",
                borderWidth: 4,
                hoverOffset: 9
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "64%",

            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        usePointStyle: true,
                        padding: 18
                    }
                },

                tooltip: {
                    callbacks: {
                        label: contexto =>
                            `${contexto.label}: ${formatoNumero(contexto.raw)}`
                    }
                }
            }
        }
    });
}

// =====================================================
// 3. TABLA RESUMEN
// =====================================================

function cargarResumen(datos) {
    const contenedor = document.getElementById("resumen-sentimientos");
    if (!contenedor) return;

    const resumen = datos.resumen || [];

    if (!resumen.length) {
        mostrarMensaje(
            "resumen-sentimientos",
            "No hay resultados para mostrar."
        );
        return;
    }

    const filas = resumen.map(item => {
        const sentimiento = String(item.sentimiento || "").toLowerCase();

        return `
            <tr>
                <td>${escaparHTML(sentimiento.toUpperCase())}</td>
                <td>${formatoNumero(item.cantidad)}</td>
                <td>${Number(item.porcentaje || 0).toFixed(2)}%</td>
            </tr>
        `;
    }).join("");

    contenedor.innerHTML = `
        <table>
            <thead>
                <tr>
                    <th>Sentimiento</th>
                    <th>Cantidad</th>
                    <th>Porcentaje</th>
                </tr>
            </thead>
            <tbody>${filas}</tbody>
        </table>
    `;
}

// =====================================================
// 4. GRAFICO POR MODULO
// =====================================================

function graficoPorModulo(datos) {
    const registros = datos.por_modulo || [];

    if (!registros.length) {
        mostrarMensaje(
            "contenedor-modulos",
            "No existen datos agrupados por módulo."
        );
        return;
    }

    const modulos = [
        ...new Set(registros.map(x => x.modulo).filter(Boolean))
    ];

    const categorias = ["positivo", "neutral", "negativo"];

    const datasets = categorias.map(categoria => ({
        label: categoria.toUpperCase(),

        data: modulos.map(modulo => {
            const fila = registros.find(x =>
                String(x.modulo) === String(modulo) &&
                String(x.clasificacion).toLowerCase() === categoria
            );

            return fila ? Number(fila.cantidad || 0) : 0;
        }),

        backgroundColor: coloresSentimientos[categoria],
        borderRadius: 6,
        borderSkipped: false
    }));

    crearGrafico("chart-modulos", {
        type: "bar",

        data: {
            labels: modulos,
            datasets
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom",
                    labels: { usePointStyle: true }
                }
            },

            scales: {
                x: {
                    stacked: true,
                    grid: { display: false }
                },

                y: {
                    stacked: true,
                    beginAtZero: true,
                    ticks: { precision: 0 }
                }
            }
        }
    });
}

// =====================================================
// 5. EVOLUCION MENSUAL
// =====================================================

function graficoMensual(datos) {
    const registros = datos.mensual || [];

    if (!registros.length) {
        mostrarMensaje(
            "contenedor-mensual",
            "No existen datos mensuales disponibles."
        );
        return;
    }

    const meses = [
        ...new Set(registros.map(x => x.mes).filter(Boolean))
    ].sort();

    const categorias = ["positivo", "neutral", "negativo"];

    const datasets = categorias.map(categoria => ({
        label: categoria.toUpperCase(),

        data: meses.map(mes => {
            const fila = registros.find(x =>
                String(x.mes) === String(mes) &&
                String(x.clasificacion).toLowerCase() === categoria
            );

            return fila ? Number(fila.cantidad || 0) : 0;
        }),

        borderColor: coloresSentimientos[categoria],
        backgroundColor: coloresSentimientos[categoria],
        pointRadius: 4,
        pointHoverRadius: 7,
        borderWidth: 3,
        tension: 0.35,
        fill: false
    }));

    crearGrafico("chart-mensual", {
        type: "line",

        data: {
            labels: meses,
            datasets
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
                    position: "bottom",
                    labels: { usePointStyle: true }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { precision: 0 }
                }
            }
        }
    });
}

// =====================================================
// 6. TABLA DE COMENTARIOS
// =====================================================

function cargarTabla(datos) {
    const contenedor = document.getElementById("tabla-sentimientos");
    if (!contenedor) return;

    const registros = datos.registros || [];

    if (!registros.length) {
        mostrarMensaje(
            "tabla-sentimientos",
            "No existen comentarios clasificados."
        );
        return;
    }

    const filas = registros.slice(0, 100).map(registro => {
        const sentimiento = String(
            registro.clasificacion || "sin clasificar"
        ).toLowerCase();

        const clase = [
            "positivo",
            "negativo",
            "neutral"
        ].includes(sentimiento) ? sentimiento : "neutral";

        return `
            <tr>
                <td>${escaparHTML(registro.fecha)}</td>
                <td>${escaparHTML(registro.modulo)}</td>
                <td>${escaparHTML(registro.comentario)}</td>
                <td>
                    <span class="etiqueta-sentimiento ${clase}">
                        ${escaparHTML(sentimiento)}
                    </span>
                </td>
            </tr>
        `;
    }).join("");

    contenedor.innerHTML = `
        <table>
            <thead>
                <tr>
                    <th>Fecha</th>
                    <th>Módulo</th>
                    <th>Comentario</th>
                    <th>Clasificación</th>
                </tr>
            </thead>

            <tbody>${filas}</tbody>
        </table>

        <p class="nota-tabla">
            Se muestran hasta 100 registros de
            ${formatoNumero(registros.length)} disponibles.
        </p>
    `;
}

// =====================================================
// 7. CARGA PRINCIPAL
// =====================================================

async function cargarSentimientos() {
    try {
        cambiarEstado("Consultando resultados...", "");

        const respuesta = await fetch(
            "/api/analitica/sentimientos",
            { cache: "no-store" }
        );

        if (!respuesta.ok) {
            throw new Error(
                `La API respondió con el estado ${respuesta.status}.`
            );
        }

        const datos = await respuesta.json();

        if (datos.estado !== "correcto") {
            throw new Error(
                datos.mensaje || "No existen resultados disponibles."
            );
        }

        cargarIndicadores(datos);
        graficoDistribucion(datos);
        cargarResumen(datos);
        graficoPorModulo(datos);
        graficoMensual(datos);
        cargarTabla(datos);

        cambiarEstado("Datos actualizados", "ok");

    } catch (error) {
        console.error("Error en análisis de sentimientos:", error);

        cambiarEstado("Error al cargar los datos", "bad");

        mostrarMensaje("resumen-sentimientos", error.message);
        mostrarMensaje("contenedor-modulos", error.message);
        mostrarMensaje("contenedor-mensual", error.message);
        mostrarMensaje("tabla-sentimientos", error.message);
    }
}

document.addEventListener(
    "DOMContentLoaded",
    cargarSentimientos
);
