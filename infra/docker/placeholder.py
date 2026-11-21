"""Placeholder service used by every container until its owner ships the real app. Owner: SEC-4.

Run with: uvicorn infra.docker.placeholder:app --host 0.0.0.0 --port 8000
Set SERVICE_NAME so /health reports which service this container stands in for.
"""

import os

from fastapi import FastAPI

SERVICE_NAME = os.environ.get("SERVICE_NAME", "unknown")

app = FastAPI(title=f"{SERVICE_NAME} (placeholder)")


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": SERVICE_NAME, "status": "placeholder"}
