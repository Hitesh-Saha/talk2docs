from contextlib import asynccontextmanager
import logging
from pathlib import Path
import sys

# Ensure `backend/` is importable whether launched via `uv run app/main.py` or `uvicorn app.main:app`.
_BACKEND_ROOT = str(Path(__file__).resolve().parent.parent)
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
import socketio
from starlette.middleware.cors import CORSMiddleware

import app.events.chat  # noqa: F401 - registers @sio.on(...) handlers as a side-effect
from app.api import api_router
from app.core.config import settings
from app.core.socket import sio
from app.db.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize relational database tables on application startup."""
    init_db()
    yield


app = FastAPI(title="Talk2Docs API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return {"message": "Welcome to Talk2Docs: The Document Ingestion and Embedding Service"}


socket_app = socketio.ASGIApp(sio, socketio_path="/ws/socket.io")
app.mount("/ws/socket.io", socket_app)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
