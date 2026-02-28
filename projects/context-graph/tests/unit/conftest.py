"""Shared fixtures for cg_integration unit tests."""

import sys
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Ensure the src directory is on the path so cg_integration can be imported
sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "src"),
)


@pytest.fixture(autouse=True)
def _reset_manager_singleton():
    """Reset the CGManager singleton before and after each test."""
    from cg_integration.cg_manager import reset_manager

    reset_manager()
    yield
    reset_manager()


@pytest.fixture
def mock_httpx_response():
    """Factory for mock httpx.Response objects."""

    def _make(
        status_code: int = 200,
        json_data: dict = None,
        text: str = "",
    ):
        resp = MagicMock()
        resp.status_code = status_code
        resp.is_success = 200 <= status_code < 300
        resp.text = text or ""
        if json_data is not None:
            resp.json.return_value = json_data
        else:
            resp.json.side_effect = Exception("No JSON body")
        return resp

    return _make


@pytest.fixture
def mock_async_client():
    """Return a mock httpx.AsyncClient with common methods stubbed."""
    client = AsyncMock()
    client.is_closed = False
    return client
