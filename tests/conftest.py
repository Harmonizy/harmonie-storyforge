import pytest


@pytest.fixture(autouse=True)
def offline_by_default(monkeypatch):
    """Tests never call Groq Whisper or run the VachanaTTS model unless a test turns them on."""
    monkeypatch.setenv("SPEECH_CHECK", "0")
    monkeypatch.setenv("VACHANA_ENABLED", "0")
    monkeypatch.delenv("TTS_ORDER", raising=False)


@pytest.fixture(autouse=True)
def _no_youtube_credentials(monkeypatch):
    """Tests use the Windsor path unless a test sets the YouTube Data API credentials itself."""
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "UPLOADER"):
        monkeypatch.delenv(k, raising=False)
