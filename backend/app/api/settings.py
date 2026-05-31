from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.settings.store import get_llm_provider, set_llm_provider

router = APIRouter(prefix="/api/settings", tags=["settings"])


class LLMSettingsResponse(BaseModel):
    provider: str


class LLMSettingsPatch(BaseModel):
    provider: str


@router.get("/llm", response_model=LLMSettingsResponse)
def get_llm_settings():
    return {"provider": get_llm_provider()}


@router.patch("/llm", response_model=LLMSettingsResponse)
def patch_llm_settings(body: LLMSettingsPatch):
    if body.provider not in ("deepseek", "dashscope"):
        raise HTTPException(
            status_code=400, detail="provider must be deepseek or dashscope"
        )
    return {"provider": set_llm_provider(body.provider)}
