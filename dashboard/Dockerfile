FROM python:3.11-slim

WORKDIR /app
COPY infra/docker/requirements-bank.txt infra/docker/requirements-dashboard.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements-dashboard.txt

RUN useradd --create-home --uid 10002 dashuser

COPY --chown=dashuser:dashuser .streamlit /app/.streamlit
COPY --chown=dashuser:dashuser dashboard /app/dashboard
COPY --chown=dashuser:dashuser scripts/verify_audit.py /app/scripts/verify_audit.py
COPY --chown=dashuser:dashuser guard/audit_log.py /app/guard/audit_log.py
COPY --chown=dashuser:dashuser bank/common/canonical.py /app/bank/common/canonical.py
RUN touch /app/scripts/__init__.py /app/guard/__init__.py /app/bank/__init__.py /app/bank/common/__init__.py \
    && chown -R dashuser:dashuser /app

USER dashuser
ENV PYTHONPATH=/app

EXPOSE 8501
HEALTHCHECK --interval=5s --timeout=3s --retries=12 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=2)"
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--theme.base=light", "--theme.primaryColor=#1d4ed8", "--theme.backgroundColor=#f8fafc", "--theme.secondaryBackgroundColor=#ffffff", "--theme.textColor=#0f172a"]
