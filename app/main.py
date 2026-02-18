import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Ensure the repo root is on sys.path so `app.*` imports work regardless of
# how this file is launched (e.g. via fastapi-cli which adds /app/app instead).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI

from app.api.routers import cv_router
from app.services.cv_inference import warmup_model
from app.services.model_weights import ensure_weights_downloaded


def _startup_model_bootstrap_enabled() -> bool:
    if os.getenv("PYTEST_CURRENT_TEST") or "pytest" in sys.modules:
        return False

    return os.getenv("MODEL_BOOTSTRAP_ON_STARTUP", "true").lower() not in {
        "0",
        "false",
        "no",
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    if _startup_model_bootstrap_enabled():
        ensure_weights_downloaded()
        warmup_model()

    yield


app = FastAPI(lifespan=lifespan)

app.include_router(cv_router)


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/test")
async def test():
    return {"message": "This is a test endpoint"}
