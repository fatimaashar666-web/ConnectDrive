
import pytest

from sqlalchemy import text


@pytest.mark.asyncio
async def test_test_database_session(db_session):
    result = await db_session.execute(text("SELECT 1"))

    assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_fastapi_test_client(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


