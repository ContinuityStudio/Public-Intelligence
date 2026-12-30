"""GET with retries, shared by the connectors that call an API."""

from __future__ import annotations

import time
from typing import Any

import httpx


def get_with_retry(
    client: httpx.Client, url: str, params: dict[str, Any] | None, retries: int, backoff_s: float
) -> httpx.Response:
    err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as e:
            err = e
            if attempt < retries - 1:
                time.sleep(backoff_s * (attempt + 1))
    raise RuntimeError(f"GET {url} failed after {retries} attempts: {err}")
