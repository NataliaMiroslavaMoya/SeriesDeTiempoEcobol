
FROM python:3.11-slim

# Instalar R y dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    r-base \
    r-base-dev \
    build-essential \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    && rm -rf /var/lib/apt/lists/*

# Directorio de trabajo
WORKDIR /app

# Copiar el proyecto
COPY . .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn

# Puerto de la aplicación
EXPOSE 10000

# Iniciar Flask mediante Gunicorn
CMD ["sh", "-c", "gunicorn --chdir /app/backend --bind 0.0.0.0:${PORT:-10000} app:app"]
