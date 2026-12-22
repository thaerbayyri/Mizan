"""Container image attestor via read-only docker-socket-proxy. Owner: SEC-1.

See docs/SPEC.md §5.3 and P2-C.
NOTE: ``guard_nginx`` sees the caller's ``bank_net`` IP address in ``X-Real-IP``.
Therefore ``image_for_ip(ip)`` matches against ``NetworkSettings.Networks.*.IPAddress``
(specifically checking ``bank_net`` first, then any attached network).
On any error, timeout, or missing container, returns ``None`` (fail-closed).
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

DEFAULT_DOCKER_HOST = "http://docker-proxy:2375"
DEFAULT_CACHE_TTL_S = 10.0


def _normalize_docker_url(docker_host: str) -> str:
    if docker_host.startswith("tcp://"):
        return "http://" + docker_host.removeprefix("tcp://")
    return docker_host.rstrip("/")


class DockerAttestor:
    """Resolves a client container IP to its Docker image ID with a short TTL cache."""

    def __init__(
        self,
        docker_host: str | None = None,
        *,
        cache_ttl_s: float = DEFAULT_CACHE_TTL_S,
        timeout_s: float = 2.0,
        client: httpx.Client | None = None,
    ) -> None:
        raw_host = docker_host or os.getenv("DOCKER_HOST", DEFAULT_DOCKER_HOST)
        self._base_url = _normalize_docker_url(raw_host)
        self._cache_ttl_s = cache_ttl_s
        self._timeout_s = timeout_s
        self._client = client
        self._cache: dict[str, tuple[float, str]] = {}

    def _fetch_containers(self) -> list[dict[str, Any]]:
        url = f"{self._base_url}/containers/json"
        if self._client is not None:
            resp = self._client.get(url, timeout=self._timeout_s)
        else:
            with httpx.Client(timeout=self._timeout_s) as client:
                resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            return []
        return data

    def _refresh_cache(self, now: float) -> None:
        containers = self._fetch_containers()
        new_cache: dict[str, tuple[float, str]] = {}
        expires_at = now + self._cache_ttl_s
        for container in containers:
            image_id = str(container.get("ImageID") or container.get("Image") or "")
            if not image_id:
                continue
            networks = (container.get("NetworkSettings") or {}).get("Networks") or {}
            for net_info in networks.values():
                if not isinstance(net_info, dict):
                    continue
                ip = net_info.get("IPAddress")
                if ip:
                    new_cache[str(ip)] = (expires_at, image_id)
        self._cache = new_cache

    def image_for_ip(self, ip: str) -> str | None:
        """Return the Docker image ID running at *ip*, or ``None`` (fail-closed)."""
        if not ip:
            return None
        now = time.monotonic()
        cached = self._cache.get(ip)
        if cached is not None and cached[0] > now:
            return cached[1]
        try:
            self._refresh_cache(now)
        except (httpx.HTTPError, ValueError, OSError):
            return None
        refreshed = self._cache.get(ip)
        if refreshed is not None and refreshed[0] > now:
            return refreshed[1]
        return None
