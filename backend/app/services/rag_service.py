from pathlib import Path
import logging

import chromadb
import pandas as pd
from chromadb.api.models.Collection import Collection
from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_KNOWLEDGE_EXTENSIONS = {".csv", ".txt", ".md"}


class RAGService:
    def __init__(self) -> None:
        self.backend_root = Path(__file__).resolve().parents[2]
        self.chroma_path = self._resolve_path(settings.chroma_path)
        self.data_dir = self._resolve_path(settings.rag_data_dir)
        self.client = chromadb.PersistentClient(path=str(self.chroma_path))
        self.collection: Collection = self.client.get_or_create_collection(
            name=settings.rag_collection_name
        )
        self.openai_client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self._initialized = False

    def _resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        if path.is_absolute():
            return path
        return self.backend_root / path

    def _embed(self, text: str) -> list[float]:
        if not self.openai_client:
            # Fallback for local demo without API key.
            return [float(len(text))]
        resp = self.openai_client.embeddings.create(
            model=settings.openai_embedding_model,
            input=text,
        )
        return resp.data[0].embedding

    def _iter_data_files(self) -> list[Path]:
        if not self.data_dir.exists():
            logger.warning("RAG data directory does not exist: %s", self.data_dir)
            return []

        files: list[Path] = []
        chroma_resolved = self.chroma_path.resolve()
        for file_path in self.data_dir.rglob("*"):
            if not file_path.is_file():
                continue
            if file_path.resolve().is_relative_to(chroma_resolved):
                continue
            if file_path.name.startswith("."):
                continue
            if file_path.suffix.lower() not in SUPPORTED_KNOWLEDGE_EXTENSIONS:
                logger.debug("Skipping unsupported file for RAG: %s", file_path)
                continue
            files.append(file_path)

        logger.info("Discovered %d knowledge files in %s", len(files), self.data_dir)
        return files

    def _rows_from_csv(self, file_path: Path) -> list[dict]:
        rows: list[dict] = []
        df = pd.read_csv(file_path, sep=";")
        for idx, row in df.iterrows():
            text = " | ".join(f"{col}: {row[col]}" for col in df.columns if pd.notna(row[col]))
            rows.append(
                {
                    "id": f"{file_path.stem}-{idx}",
                    "text": text,
                    "source": str(file_path.relative_to(self.backend_root)),
                }
            )
        return rows

    def _rows_from_text(self, file_path: Path) -> list[dict]:
        content = file_path.read_text(encoding="utf-8", errors="ignore").strip()
        if not content:
            return []
        return [
            {
                "id": file_path.as_posix().replace("/", "-"),
                "text": content,
                "source": str(file_path.relative_to(self.backend_root)),
            }
        ]

    def _load_rows(self) -> list[dict]:
        rows: list[dict] = []
        for file_path in self._iter_data_files():
            try:
                if file_path.suffix.lower() == ".csv":
                    file_rows = self._rows_from_csv(file_path)
                else:
                    file_rows = self._rows_from_text(file_path)
            except Exception as exc:
                logger.warning("Failed to parse data file %s: %s", file_path, exc)
                continue

            rows.extend(file_rows)
            logger.debug("Loaded %d rows from %s", len(file_rows), file_path)

        logger.info("Prepared %d knowledge rows for indexing", len(rows))
        return rows

    def ensure_index(self) -> None:
        if self._initialized:
            return
        if self.collection.count() > 0:
            logger.info("RAG collection already initialized with %d vectors", self.collection.count())
            self._initialized = True
            return
        rows = self._load_rows()
        if not rows:
            logger.warning("No data loaded for RAG indexing")
            self._initialized = True
            return
        ids = [r["id"] for r in rows]
        docs = [r["text"] for r in rows]
        metas = [{"source": r["source"]} for r in rows]
        vectors = [self._embed(text) for text in docs]
        self.collection.add(ids=ids, documents=docs, embeddings=vectors, metadatas=metas)
        logger.info("RAG index initialized: %d chunks added", len(ids))
        self._initialized = True

    def retrieve(self, query: str, top_k: int | None = None) -> list[str]:
        self.ensure_index()
        k = top_k or settings.rag_top_k
        if self.collection.count() == 0:
            logger.debug("RAG retrieve skipped: empty collection")
            return []
        query_vector = self._embed(query)
        result = self.collection.query(query_embeddings=[query_vector], n_results=k)
        docs = result.get("documents", [[]])[0]
        logger.debug("RAG retrieved %d chunks for query", len(docs))
        return docs


rag_service = RAGService()
