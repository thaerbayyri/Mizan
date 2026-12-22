FROM python:3.11-slim

WORKDIR /app
COPY infra/docker/requirements-bank.txt infra/docker/requirements-dashboard.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-dashboard.txt

COPY dashboard /app/dashboard
COPY scripts/verify_audit.py /app/scripts/verify_audit.py
COPY guard/audit_log.py /app/guard/audit_log.py
COPY bank/common/canonical.py /app/bank/common/canonical.py
RUN touch /app/scripts/__init__.py /app/guard/__init__.py /app/bank/__init__.py /app/bank/common/__init__.py
ENV PYTHONPATH=/app

EXPOSE 8501 8502
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
