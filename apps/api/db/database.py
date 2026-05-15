from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from shared.config.settings import settings
from shared.models.incident import Base

DATABASE_URL = settings.database_url

if DATABASE_URL.startswith("sqlite+aiosqlite:///./"):
    db_path = Path(DATABASE_URL.replace("sqlite+aiosqlite:///./", "", 1))
    db_path.parent.mkdir(parents=True, exist_ok=True)

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if DATABASE_URL.startswith("sqlite"):
            columns = await conn.execute(text("PRAGMA table_info(incident_workflows)"))
            column_names = {row[1] for row in columns.fetchall()}
            if "error" not in column_names:
                await conn.execute(text("ALTER TABLE incident_workflows ADD COLUMN error VARCHAR"))
            if "findings" not in column_names:
                await conn.execute(text("ALTER TABLE incident_workflows ADD COLUMN findings JSON"))
            if "fix_proposal" not in column_names:
                await conn.execute(text("ALTER TABLE incident_workflows ADD COLUMN fix_proposal VARCHAR"))
