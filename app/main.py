from fastapi import FastAPI
from app.api.health import router

app = FastAPI()

@app.get("/")
def read_root():
    return {"Welcome to TaskDis"}

@app.get("/item/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}

# register routes
app.include_router(router)
