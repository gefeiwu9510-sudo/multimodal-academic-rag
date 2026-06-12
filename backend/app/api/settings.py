from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.settings.store import (
    get_llm_provider,
    get_parser_mode,
    set_llm_provider,
    set_parser_mode,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])


class LLMSettingsResponse(BaseModel):
    provider: str


class LLMSettingsPatch(BaseModel):
    provider: str


class ParserSettingsResponse(BaseModel):
    parser: str


class ParserSettingsPatch(BaseModel):
    parser: str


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


@router.get("/parser", response_model=ParserSettingsResponse)
def get_parser_settings():
    return {"parser": get_parser_mode()}


@router.patch("/parser", response_model=ParserSettingsResponse)
def patch_parser_settings(body: ParserSettingsPatch):
    if body.parser not in ("docling", "mineru"):
        raise HTTPException(
            status_code=400, detail="parser must be docling or mineru"
        )
    return {"parser": set_parser_mode(body.parser)}
