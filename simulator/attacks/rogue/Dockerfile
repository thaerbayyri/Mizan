# Intentionally DIFFERENT base image from bank/Dockerfile so ImageID differs.
# Owner: SEC-4 (P2-A).
FROM python:3.11-alpine

RUN apk add --no-cache curl \
    && pip install --no-cache-dir httpx

WORKDIR /app
COPY simulator/attacks/rogue/attacker.py /app/attacker.py

EXPOSE 8000
CMD ["python", "/app/attacker.py"]
