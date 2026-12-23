# Multi-stage image for bank services. Owner: SEC-4. Build context: repo root.
# Each service target adds a distinct label + CMD so every privileged service gets
# a unique image digest for guard/trusted_images.lock.json.
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY infra/docker/requirements-bank.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-bank.txt

RUN useradd --create-home --uid 10001 app
COPY --chown=app:app bank /app/bank
COPY --chown=app:app simulator /app/simulator
COPY --chown=app:app infra/keys/registry.json /app/infra/keys/registry.json
USER app

EXPOSE 8000

FROM base AS payments_svc
LABEL com.flowguard.service="payments_svc"
CMD ["uvicorn", "bank.payments_svc:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS approvals_svc
LABEL com.flowguard.service="approvals_svc"
CMD ["uvicorn", "bank.approvals_svc:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS limits_svc
LABEL com.flowguard.service="limits_svc"
CMD ["uvicorn", "bank.limits_svc:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS payroll_svc
LABEL com.flowguard.service="payroll_svc"
CMD ["uvicorn", "bank.payroll_svc:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS recorder
LABEL com.flowguard.service="recorder"
CMD ["python", "-m", "bank.recorder"]

FROM base AS signer_gateway
LABEL com.flowguard.service="signer_gateway"
CMD ["uvicorn", "bank.signer_gateway:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS simulator
LABEL com.flowguard.service="simulator"
CMD ["python", "simulator/normal_day.py", "--seed", "42"]
