from fastapi import FastAPI
from sqlalchemy import inspect, text

from app.api.chat import router as chat_router
from app.api.papers import router as papers_router
from app.api.settings import router as settings_router
from app.api.storage_local import router as storage_router
from app.db.session import Base, engine

app = FastAPI(title="MultiModeRAG")

Base.metadata.create_all(bind=engine)


def _migrate_sqlite() -> None:
    if engine.dialect.name != "sqlite":
        return
    cols = {c["name"] for c in inspect(engine).get_columns("messages")}
    if "created_at" not in cols:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE messages ADD COLUMN created_at DATETIME"))
            conn.execute(text("UPDATE messages SET created_at = CURRENT_TIMESTAMP"))


_migrate_sqlite()
app.include_router(papers_router)
app.include_router(chat_router)
app.include_router(settings_router)
app.include_router(storage_router)


@app.get("/health")
def health():
    return {"status": "ok"}
