from app.db.models import Settings as SettingsModel
from app.db.session import SessionLocal

LLM_PROVIDER_KEY = "llm_provider"


def get_llm_provider() -> str:
    db = SessionLocal()
    try:
        row = db.query(SettingsModel).filter_by(key=LLM_PROVIDER_KEY).first()
        return row.value if row else "deepseek"
    finally:
        db.close()


def set_llm_provider(provider: str) -> str:
    db = SessionLocal()
    try:
        row = db.query(SettingsModel).filter_by(key=LLM_PROVIDER_KEY).first()
        if row:
            row.value = provider
        else:
            db.add(SettingsModel(key=LLM_PROVIDER_KEY, value=provider))
        db.commit()
        return provider
    finally:
        db.close()
