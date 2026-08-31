from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings


app = FastAPI(
    title=settings.app_name
)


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


@app.get("/")
def root():
    return {
        "message": "Vasooli AI is running",
        "environment": settings.environment,
        "max_retry_attempts": (
            settings.max_retry_attempts
        ),
        "high_value_threshold": (
            settings.high_value_threshold
        ),
    }


app.include_router(router)