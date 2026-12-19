from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

DATABASE_URL = settings.database_url

engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = async_sessionmaker(expire_on_commit=False, autoflush=False, bind=engine)


async def get_db():
    async with SessionLocal() as db:
        yield db
