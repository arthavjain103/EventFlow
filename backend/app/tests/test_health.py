"""
Health Check Endpoint Test

RED test: This will fail until the application is properly wired up.
Tests the /health endpoint to verify basic API functionality.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(async_client: AsyncClient):
    """
    Test the /health endpoint returns 200 OK.
    
    This is the first RED test in our TDD process.
    Expected to fail until main.py is properly configured and running.
    """
    response = await async_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
