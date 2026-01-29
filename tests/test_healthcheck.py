"""Tests for healthcheck endpoint."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_healthcheck_returns_200(client: AsyncClient) -> None:
    """Test that healthcheck endpoint returns HTTP 200."""
    response = await client.get("/healthcheck")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_healthcheck_response_structure(client: AsyncClient) -> None:
    """Test that healthcheck response has correct structure."""
    response = await client.get("/healthcheck")
    data = response.json()

    assert "status" in data
    assert "version" in data
    assert "service" in data


@pytest.mark.asyncio
async def test_healthcheck_status_ok(client: AsyncClient) -> None:
    """Test that healthcheck returns status 'ok'."""
    response = await client.get("/healthcheck")
    data = response.json()

    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_healthcheck_service_name(client: AsyncClient) -> None:
    """Test that healthcheck returns correct service name."""
    response = await client.get("/healthcheck")
    data = response.json()

    assert data["service"] == "ai-platform-interactionapi"


@pytest.mark.asyncio
async def test_healthcheck_version_present(client: AsyncClient) -> None:
    """Test that healthcheck returns a version string."""
    response = await client.get("/healthcheck")
    data = response.json()

    assert isinstance(data["version"], str)
    assert len(data["version"]) > 0
