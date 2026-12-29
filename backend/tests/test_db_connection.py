import pytest
from sqlalchemy import text

from app.db.session import engine


@pytest.mark.asyncio
async def test_database_connection():
    async with engine.connect() as connection:
        result = await connection.execute(
            text("SELECT version()")
        )

        version = result.scalar_one()

        assert "PostgreSQL" in version

