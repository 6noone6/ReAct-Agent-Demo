import pytest

from llm.model import Model


def test_validate_startup_config_missing_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_BASE", "https://example.com/v1")
    model = Model()
    with pytest.raises(ValueError):
        model.validate_startup_config()


def test_validate_startup_config_missing_base_url(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "abc")
    monkeypatch.delenv("OPENAI_API_BASE", raising=False)
    model = Model()
    with pytest.raises(ValueError):
        model.validate_startup_config()


def test_validate_startup_config_success(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "abc")
    monkeypatch.setenv("OPENAI_API_BASE", "https://example.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5-chat-latest")
    model = Model()
    model.validate_startup_config()
