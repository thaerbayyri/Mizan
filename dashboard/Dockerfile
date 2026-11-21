# Image for dashboard. Owner: AI-1. Build context: repo root.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY infra/docker/requirements-bank.txt infra/docker/requirements-dashboard.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-dashboard.txt

RUN useradd --create-home --uid 10001 app
COPY --chown=app:app . /app
USER app

EXPOSE 8000
CMD ["uvicorn", "infra.docker.placeholder:app", "--host", "0.0.0.0", "--port", "8000"]
