from app.services.llm.dashscope import DashScopeClient
from app.services.llm.deepseek import DeepSeekClient
from app.services.settings.store import get_llm_provider


def get_llm_client():
    provider = get_llm_provider()
    if provider == "dashscope":
        return DashScopeClient()
    return DeepSeekClient()
