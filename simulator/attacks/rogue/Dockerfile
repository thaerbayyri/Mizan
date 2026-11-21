# Rogue "attacker" image for scenarios 1 and 7. Owner: SEC-4 (P2-A).
# Deliberately a DIFFERENT base and package set so its image digest is never in the pinned allowlist.
FROM python:3.11-alpine

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir fastapi "uvicorn" httpx && apk add --no-cache curl

COPY infra/__init__.py /app/infra/__init__.py
COPY infra/docker/ /app/infra/docker/
COPY simulator/ /app/simulator/

EXPOSE 8000
CMD ["uvicorn", "infra.docker.placeholder:app", "--host", "0.0.0.0", "--port", "8000"]
