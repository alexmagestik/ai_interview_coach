import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.chat import router as chat_router
from app.routes.sessions import router as sessions_router
from app.services.database_logger import database_logger
from app.services.rag_service import rag_service

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, debug=settings.debug)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions_router)
app.include_router(chat_router)


@app.on_event("startup")
def startup() -> None:
    logger.info("Starting backend service: %s", settings.app_name)
    logger.debug("RAG data dir: %s | Chroma path: %s", settings.rag_data_dir, settings.chroma_path)
    database_logger.init_db()
    logger.info("Action log database ready: %s", settings.sqlite_db_path)
    rag_service.ensure_index()
    logger.info("Backend startup complete")


@app.get("/health")
def health() -> dict:
    logger.debug("Health endpoint called")
    return {"status": "ok", "service": settings.app_name}
