# apps/api/db/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
import os

# Use aioqlite for async SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./sentinal.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

async def init_db():
    """Create tables (placeholder)"""
    async with engine.begin() as conn:
        # await conn.run_sync(Base.metadata.create_all)
        pass  # We'll add real models in Iteration 2