from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Interview Coach API"
    debug: bool = True
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    chroma_path: str = "data/chroma"
    rag_data_dir: str = "data"
    rag_collection_name: str = "interview_knowledge"
    history_limit: int = 12
    rag_top_k: int = 5
    log_level: str = "DEBUG"
    sqlite_db_path: str = "data/action_logs.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
