from fastapi import FastAPI

from app.api.routes_calls import router as calls_router
from app.db.database import init_db

app = FastAPI(title="BPO Call Analysis API")

app.include_router(calls_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
