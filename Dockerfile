# Imagen base ligera (slim, no full) -> menor superficie de ataque y menor peso
FROM python:3.12-slim AS base

# Buenas prácticas: no correr como root
RUN addgroup --system app && adduser --system --ingroup app app

WORKDIR /app

# Copiamos solo requirements primero -> aprovecha la cache de capas de Docker
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
