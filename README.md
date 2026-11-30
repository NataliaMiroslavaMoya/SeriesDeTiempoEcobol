# 🌿 EcoBol
### Plataforma inteligente para la exploración, consulta y análisis de la biodiversidad de Bolivia

<p align="center">
  <strong>Conociendo, analizando y protegiendo la riqueza natural de Bolivia.</strong>
</p>
 <a>Link Del Dashboard :  
 </a>

https://seriesdetiempoecobol.onrender.com/analitica/mapa

## 🌎 Descripción del proyecto

**EcoBol** es una plataforma web desarrollada para facilitar el acceso a información sobre la biodiversidad, los ecosistemas y las áreas protegidas de Bolivia.

El proyecto integra herramientas de desarrollo web, procesamiento de información, análisis de datos y automatización para ofrecer una experiencia interactiva mediante la cual los usuarios pueden consultar información sobre la riqueza natural del país.

La plataforma cuenta con un chatbot especializado en biodiversidad boliviana, módulos de análisis ambiental y herramientas de visualización que permiten explorar información de una manera sencilla, organizada y dinámica.

EcoBol busca aprovechar la tecnología para acercar el conocimiento ambiental a estudiantes, investigadores y personas interesadas en conocer y valorar el patrimonio natural de Bolivia.

---

## 🎯 Objetivos del proyecto

### Objetivo general

Desarrollar una plataforma web inteligente que permita consultar, organizar, analizar y visualizar información relacionada con la biodiversidad de Bolivia, mediante la integración de herramientas de desarrollo web y análisis de datos.

### Objetivos específicos

- Facilitar la búsqueda de información sobre fauna, flora y áreas protegidas de Bolivia.
- Implementar un chatbot que responda preguntas relacionadas con el patrimonio natural boliviano.
- Integrar información obtenida mediante procesos automatizados de recopilación de datos.
- Desarrollar módulos de análisis y visualización de información ambiental.
- Presentar los resultados mediante gráficos, indicadores y representaciones interactivas.
- Promover el conocimiento y la valoración de la biodiversidad nacional.

---

## ✨ Funcionalidades principales

### 🤖 1. Chatbot EcoBol

Un asistente virtual especializado en biodiversidad boliviana que permite realizar consultas mediante lenguaje natural.

Entre sus características se encuentran:

- Consultas sobre especies de fauna y flora.
- Información sobre parques nacionales y áreas protegidas.
- Búsqueda de información por categorías.
- Filtros por departamento y tipo de información.
- Presentación de respuestas descriptivas.
- Acceso a enlaces y fuentes de información complementarias.

### 🌱 2. Información sobre biodiversidad

La plataforma organiza información relacionada con los recursos naturales de Bolivia.

Se contemplan diferentes categorías de consulta:

- Fauna.
- Flora.
- Áreas protegidas.
- Ecosistemas.
- Regiones naturales.
- Información ambiental.

La información se presenta de manera estructurada para facilitar su búsqueda y comprensión.

### 📊 3. Módulo de análisis ambiental

EcoBol incorpora un espacio de análisis de datos que permite explorar información mediante diferentes herramientas de procesamiento y visualización.

Entre sus elementos se encuentran:

- Gráficos estadísticos.
- Indicadores y resúmenes de información.
- Visualizaciones de datos ambientales.
- Representaciones geográficas.
- Análisis de información recopilada.

### 🗺️ 4. Visualización geográfica

El proyecto incorpora herramientas de representación geográfica para facilitar la exploración de información relacionada con el territorio boliviano.

Mediante mapas interactivos es posible presentar datos y ubicaciones de interés ambiental.

### 🔎 5. Recopilación automatizada de información

El sistema integra procesos de recopilación de información mediante scripts desarrollados en R, permitiendo obtener y procesar contenido que complementa la base de datos de la plataforma.

---

## 🛠️ Tecnologías utilizadas

| Tecnología | Aplicación dentro del proyecto |
|---|---|
| Python | Lógica principal del backend |
| Flask | Servidor web y API |
| R | Procesamiento y análisis de información |
| HTML5 | Estructura de las páginas |
| CSS3 | Diseño y presentación visual |
| JavaScript | Interactividad y comunicación con el servidor |
| Pandas | Manipulación y procesamiento de datos |
| Leaflet | Visualización de mapas interactivos |
| JSON | Almacenamiento e intercambio de información |
| CSV | Organización de datos estructurados |
| Git y GitHub | Control de versiones y almacenamiento del código |

---

## 🏗️ Arquitectura general

EcoBol utiliza una arquitectura organizada en diferentes componentes que trabajan conjuntamente para ofrecer sus funcionalidades.

### Backend

Desarrollado principalmente en Python mediante Flask. Se encarga de gestionar las solicitudes, procesar las consultas del chatbot, proporcionar información a la interfaz y conectar los módulos de análisis.

### Frontend

Desarrollado con HTML, CSS y JavaScript. Presenta la información al usuario mediante páginas web, formularios, filtros, tarjetas, gráficos y elementos interactivos.

### Módulo de análisis

Integra herramientas de Python y R para procesar información, generar resultados analíticos y proporcionar datos para las visualizaciones.

### Flujo general del sistema

```text
             USUARIO
                |
                v
        INTERFAZ WEB ECOBOL
         HTML - CSS - JS
                |
                v
          SERVIDOR FLASK
                |
       +--------+--------+
       |                 |
       v                 v
   CHATBOT          ANALÍTICA
       |                 |
       v                 v
  BASE DE DATOS     PYTHON Y R
       |                 |
       v                 v
 INFORMACIÓN       RESULTADOS Y
 AMBIENTAL         VISUALIZACIONES
       |                 |
       +--------+--------+
                |
                v
        RESPUESTA AL USUARIO
```

---

## 📁 Estructura del proyecto

La organización general del proyecto se distribuye en los siguientes directorios:

```text
EcoBol/
│
├── backend/
│   ├── app.py
│   │
│   ├── chatbot/
│   │   ├── __init__.py
│   │   ├── chatbot.py
│   │   └── data/
│   │
│   └── analitica/
│       ├── api.py
│       ├── sentimientos/
│       ├── series_temporales/
│       └── output/
│
├── frontend/
│   ├── img/
│   │
│   ├── chatbot/
│   │   ├── index.html
│   │   ├── style.css
│   │   └── script.js
│   │
│   └── ...
│
├── .gitignore
├── README.md
└── requirements.txt
```

*Nota: esta es una representación general; los directorios y archivos deben coincidir con la estructura definitiva del repositorio.*

---

## ⚙️ Instalación y ejecución

Para ejecutar EcoBol en un entorno local, se deben seguir estos pasos:

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU-USUARIO/EcoBol.git
```

### 2. Ingresar al proyecto

```bash
cd EcoBol
```

### 3. Crear un entorno virtual

```bash
python -m venv .venv
```

### 4. Activar el entorno virtual

En Windows:

```cmd
.venv\Scripts\activate
```

### 5. Instalar las dependencias

Si el proyecto incluye `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 6. Ejecutar la aplicación

```bash
python backend/app.py
```

### 7. Abrir la plataforma

Ingresar desde el navegador a:

```text
http://127.0.0.1:5000/
```

**Requisito adicional:** para utilizar las funcionalidades que dependen de R, es necesario contar con R instalado y configurar correctamente su ejecución desde el backend.

---

## 📌 Alcance del proyecto

EcoBol está orientado al desarrollo de una herramienta tecnológica que facilite el acceso a información ambiental de Bolivia.

Su alcance contempla la integración de consultas automatizadas, organización de información, procesamiento de datos y visualizaciones que permitan explorar diferentes aspectos de la biodiversidad nacional.

La plataforma constituye una propuesta que combina desarrollo de software y análisis de datos como apoyo a la difusión del conocimiento ambiental.

---

## 🚀 Proyección del proyecto

Entre las posibilidades de ampliación de EcoBol se consideran:

- Incorporar nuevas fuentes de información ambiental.
- Ampliar el catálogo de especies de flora y fauna.
- Mejorar las capacidades de consulta del chatbot.
- Incorporar nuevos indicadores y análisis estadísticos.
- Ampliar las visualizaciones geográficas.
- Integrar nuevas herramientas de análisis y predicción.

---

## 👩‍💻 Desarrollo

**Proyecto:** EcoBol – Plataforma de biodiversidad y análisis ambiental de Bolivia.

**Área:** Desarrollo de software, análisis de datos y medio ambiente.

**País:** Bolivia 🇧🇴

---

## 🌿 EcoBol

**La tecnología como herramienta para conocer, comprender y valorar nuestra biodiversidad.**

