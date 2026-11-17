"""Shared HTTP session with a polite User-Agent and retry/backoff."""

from __future__ import annotations

import threading

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import USER_AGENT

_local = threading.local()


def session() -> requests.Session:
    """Return a per-thread session (requests.Session is not thread-safe)."""
    s = getattr(_local, "session", None)
    if s is None:
        s = requests.Session()
        s.headers["User-Agent"] = USER_AGENT
        retry = Retry(
            total=6,
            backoff_factor=1.0,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST"),
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_maxsize=16)
        s.mount("https://", adapter)
        _local.session = s
    return s


def get_json(url: str, params: dict | None = None, timeout: float = 60) -> dict:
    r = session().get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()
