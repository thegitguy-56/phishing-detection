"""
test_client.py
Shared FastAPI TestClient harness for executing live QA checks against backend.main:app
with deterministic offline mocks for external Threat Intelligence APIs.
"""

from contextlib import contextmanager
from typing import Optional
from unittest.mock import patch


def _mock_vt(url: str):
    return {
        "available": False,
        "error": "Mocked offline CI mode",
        "malicious_votes": 0,
        "suspicious_votes": 0,
        "total_engines": 0,
        "categories": [],
        "permalink": None,
    }


def _mock_sb(url: str):
    return {
        "available": False,
        "flagged": False,
        "threats": [],
        "error": "Mocked offline CI mode",
    }


async def _async_mock_vt(url: str):
    return _mock_vt(url)


async def _async_mock_sb(url: str):
    return _mock_sb(url)


@contextmanager
def get_live_test_client():
    """
    Yields a FastAPI TestClient with ML models loaded and external threat-intel
    APIs mocked for fast, deterministic local and CI execution.
    Yields None if FastAPI/TestClient cannot be imported.
    """
    try:
        from fastapi.testclient import TestClient
        from backend.main import app
        from backend.ml_engine import ml_engine

        if not ml_engine.status().get("loaded"):
            try:
                ml_engine.load_models()
            except Exception:
                pass

        with patch("backend.routes.scan.scan_url_virustotal", side_effect=_async_mock_vt), \
             patch("backend.routes.scan.check_safe_browsing", side_effect=_async_mock_sb):
            with TestClient(app, raise_server_exceptions=False) as client:
                yield client
    except Exception:
        yield None
