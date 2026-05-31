from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Hybrid dev: .env at repo root; full-docker api service uses backend/.env via cwd
_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILES = (str(_ROOT / ".env"), ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILES, extra="ignore")

    database_url: str = "sqlite:///./data/multimode.db"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "paper_chunks"

    oss_endpoint: str = ""
    oss_bucket: str = ""
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""

    siliconflow_api_key: str = ""
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    embedding_model: str = "BAAI/bge-m3"

    deepseek_api_key: str = ""
    dashscope_api_key: str = ""

    llm_provider: str = "deepseek"
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-chat"
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_model: str = "qwen-max"
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    rerank_top_k_recall: int = 25
    rerank_top_k_final: int = 5

    parser: str = "docling"


settings = Settings()
