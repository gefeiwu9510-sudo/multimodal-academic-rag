from unittest.mock import patch

from app.services.settings.store import get_llm_provider, set_llm_provider


def test_get_llm_settings_defaults_to_deepseek(client):
    with patch("app.api.settings.get_llm_provider", return_value="deepseek"):
        response = client.get("/api/settings/llm")
    assert response.status_code == 200
    assert response.json()["provider"] == "deepseek"


def test_patch_llm_provider(client, db_session):
    with patch("app.api.settings.set_llm_provider") as set_provider, patch(
        "app.api.settings.get_llm_provider", return_value="dashscope"
    ):
        set_provider.return_value = "dashscope"
        response = client.patch("/api/settings/llm", json={"provider": "dashscope"})
    assert response.status_code == 200
    assert response.json()["provider"] == "dashscope"
