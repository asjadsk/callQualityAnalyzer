from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_calls import router as calls_router
from app.db.database import init_db

app = FastAPI(title="BPO Call Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(calls_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
