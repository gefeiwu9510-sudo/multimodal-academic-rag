from unittest.mock import patch

from app.services.settings.store import get_llm_provider, set_llm_provider


def test_get_and_set_llm_provider(db_session):
    with patch("app.services.settings.store.SessionLocal") as session_local:
        session_local.return_value = db_session
        assert get_llm_provider() == "deepseek"
        set_llm_provider("dashscope")
        assert get_llm_provider() == "dashscope"
        set_llm_provider("deepseek")
