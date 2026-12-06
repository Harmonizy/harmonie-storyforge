import io
import json
import urllib.error

import pytest

import insights


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv("GEMINI_TTS", "K")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(insights, "RETRY_DELAYS", (0, 0))
    monkeypatch.setattr(insights, "INSIGHT_MODELS", ["m1", "m2"])


def reply(text, sources=()):
    cand = {"content": {"parts": [{"text": text}]},
            "groundingMetadata": {"groundingChunks": [{"web": {"uri": u}} for u in sources]}}
    return FakeResponse(json.dumps({"candidates": [cand]}).encode())


def err(req, code):
    return urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(b'{"error": {"message": "nope K"}}'))


def test_falls_back_on_quota_and_overload():
    calls = []

    def opener(req, timeout=None):
        calls.append(req.full_url.split("/models/")[1].split(":")[0])
        if calls[-1] == "m1":
            raise err(req, 503 if len(calls) < 3 else 429)
        return reply("ok")
    text, model, _ = insights.generate([{"text": "q"}], opener=opener)
    assert (text, model) == ("ok", "m2") and calls == ["m1", "m1", "m1", "m2"]


def test_all_models_refuse_hides_key():
    with pytest.raises(insights.InsightUnavailable) as e:
        insights.generate([{"text": "q"}], opener=lambda req, timeout=None: (_ for _ in ()).throw(err(req, 429)))
    assert "m1: HTTP 429" in str(e.value) and "K" not in str(e.value).replace("HTTP", "")


def test_analyze_video_sends_youtube_url_and_parses_lesson():
    sent = []

    def opener(req, timeout=None):
        sent.append(json.loads(req.data))
        return reply("วิเคราะห์...\nLESSON: ตัดฉากแนะนำตัวให้สั้นลง")
    r = insights.analyze_video("https://www.youtube.com/watch?v=abc", {"views": 10}, opener=opener)
    parts = sent[0]["contents"][0]["parts"]
    assert parts[0] == {"file_data": {"file_uri": "https://www.youtube.com/watch?v=abc"}}
    assert '"views": 10' in parts[1]["text"]
    assert r["lesson"] == "ตัดฉากแนะนำตัวให้สั้นลง" and r["model"] == "m1"


def test_trends_uses_search_and_returns_sources():
    sent = []

    def opener(req, timeout=None):
        sent.append(json.loads(req.data))
        return reply("เทรนด์...", ["https://a.example", "https://b.example"])
    r = insights.trends("Thailand", opener=opener)
    assert sent[0]["tools"] == [{"google_search": {}}]
    assert r["sources"] == ["https://a.example", "https://b.example"]


def test_no_key(monkeypatch):
    monkeypatch.delenv("GEMINI_TTS")
    with pytest.raises(insights.InsightUnavailable, match="no Gemini key"):
        insights.generate([{"text": "q"}])
