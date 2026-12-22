FROM python:3.11-slim

WORKDIR /app
COPY infra/docker/requirements-bank.txt infra/docker/requirements-dashboard.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-dashboard.txt

COPY dashboard /app/dashboard
ENV PYTHONPATH=/app

EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
