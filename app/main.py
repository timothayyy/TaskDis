from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlalchemy import text
from app.db.session import engine
from app.api.health import router

@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        yield
    finally:
        await engine.dispose()

app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"message": "Welcome to TaskDis"}

# register routes
app.include_router(router)
