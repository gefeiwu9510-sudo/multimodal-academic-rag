from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.api.papers import router as papers_router
from app.api.settings import router as settings_router
from app.db.session import Base, engine

app = FastAPI(title="MultiModeRAG")

Base.metadata.create_all(bind=engine)
app.include_router(papers_router)
app.include_router(chat_router)
app.include_router(settings_router)


@app.get("/health")
def health():
    return {"status": "ok"}
