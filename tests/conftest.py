import pytest


@pytest.fixture(autouse=True)
def offline_by_default(monkeypatch):
    """Tests never call Groq Whisper or run the VachanaTTS model unless a test turns them on."""
    monkeypatch.setenv("SPEECH_CHECK", "0")
    monkeypatch.setenv("VACHANA_ENABLED", "0")
    monkeypatch.delenv("TTS_ORDER", raising=False)
