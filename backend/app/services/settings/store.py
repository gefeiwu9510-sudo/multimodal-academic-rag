from app.config import settings
from app.db.models import Settings as SettingsModel
from app.db.session import SessionLocal

LLM_PROVIDER_KEY = "llm_provider"
PARSER_KEY = "parser"


def get_llm_provider() -> str:
    db = SessionLocal()
    try:
        row = db.query(SettingsModel).filter_by(key=LLM_PROVIDER_KEY).first()
        return row.value if row else settings.llm_provider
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


def get_parser_mode() -> str:
    db = SessionLocal()
    try:
        row = db.query(SettingsModel).filter_by(key=PARSER_KEY).first()
        return row.value if row else settings.parser
    finally:
        db.close()


def set_parser_mode(parser: str) -> str:
    db = SessionLocal()
    try:
        row = db.query(SettingsModel).filter_by(key=PARSER_KEY).first()
        if row:
            row.value = parser
        else:
            db.add(SettingsModel(key=PARSER_KEY, value=parser))
        db.commit()
        return parser
    finally:
        db.close()
