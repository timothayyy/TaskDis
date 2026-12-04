from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()

@app.get("/")
def read_root():
    return {"Welcome to TaskDis"}

@app.get("/item/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}

class HealthResponse(BaseModel):
    status: str = "OK"

@app.get("/health", tags=["Health"], status_code=status.HTTP_200_OK, response_model=HealthResponse)

async def health_check() -> HealthResponse:
    return HealthResponse(status="OK")


