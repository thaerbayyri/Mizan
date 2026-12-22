FROM python:3.11-slim

WORKDIR /app
COPY infra/docker/requirements-bank.txt infra/docker/requirements-guard.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-guard.txt

RUN useradd -m -u 10001 guarduser

COPY bank/common /app/bank/common
COPY guard /app/guard
COPY simulator/common.py /app/simulator/common.py
COPY infra/keys/registry.json /app/infra/keys/registry.json

RUN chown -R guarduser:guarduser /app
USER guarduser

ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["uvicorn", "guard.api:app", "--host", "0.0.0.0", "--port", "8000"]
