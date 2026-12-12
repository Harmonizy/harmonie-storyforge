import io
import json
import urllib.error

import pytest

import llm
import trends


class FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv("GEMINI_TTS", "G")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_PROVIDERS", raising=False)
    monkeypatch.setattr(llm, "RETRY_DELAYS", (0, 0))
    monkeypatch.setattr(llm, "MODELS", {"gemini": ["g1"], "groq": ["q1", "q2"], "openrouter": ["o1:free"]})


def http_error(req, code, body=b"{}"):
    return urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(body))


def chat(text):
    return FakeResponse(json.dumps({"choices": [{"message": {"content": text}}]}).encode())


def gemini(text):
    return FakeResponse(json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]}).encode())


def test_write_route_tries_gemini_then_groq_models():
    seen = []

    def opener(req, timeout=None):
        body = json.loads(req.data)
        seen.append(body.get("model") or "g1")
        assert req.get_header("User-agent").startswith("storyforge")  # Groq's Cloudflare blocks Python's UA
        if "generativelanguage" in req.full_url:
            raise http_error(req, 429)
        if body["model"] == "q1":
            raise http_error(req, 429)
        assert req.get_header("Authorization") == "Bearer proxy-injected"
        return chat('{"ok": true}')
    result, model = llm.generate("write", "sys", "p", json_mode=True, opener=opener)
    assert result == {"ok": True} and model == "groq/q2" and seen == ["g1", "q1", "q2"]


def test_key_error_skips_the_rest_of_that_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDERS", "groq,openrouter")
    seen = []

    def opener(req, timeout=None):
        body = json.loads(req.data)
        seen.append(body.get("model"))
        if "groq" in req.full_url:
            raise http_error(req, 403)
        return chat("fine")
    _, model = llm.generate("digest", "s", "p", opener=opener)
    assert model == "openrouter/o1:free" and seen == ["q1", "o1:free"]


def test_validation_failure_moves_on():
    replies = iter(['{"n": 1}', '{"n": 5}'])

    def opener(req, timeout=None):
        return gemini(next(replies)) if "generativelanguage" in req.full_url else chat(next(replies))
    result, model = llm.generate("write", "s", "p", json_mode=True, opener=opener,
                                 validate=lambda r: [] if r["n"] > 3 else ["too small"])
    assert result == {"n": 5} and model == "groq/q1"


def test_openrouter_only_free_models(monkeypatch):
    monkeypatch.setenv("LLM_OPENROUTER_MODELS", "paid/model,good/model:free")
    import importlib
    reloaded = importlib.reload(llm)
    try:
        assert reloaded.MODELS["openrouter"] == ["good/model:free"]
    finally:
        monkeypatch.delenv("LLM_OPENROUTER_MODELS")
        importlib.reload(llm)


def test_parse_json_from_fenced_reply():
    assert llm.parse_json('Here:\n```json\n{"a": [1]}\n```') == {"a": [1]}


def test_all_fail():
    def opener(req, timeout=None):
        raise http_error(req, 503)
    with pytest.raises(llm.LLMUnavailable):
        llm.generate("digest", "s", "p", opener=opener)


RSS = """<?xml version="1.0"?><rss xmlns:ht="https://trends.google.com/trending/rss"><channel>
<item><title>ผีบ้านร้าง</title><link>x</link><ht:approx_traffic>2000+</ht:approx_traffic>
<ht:news_item><ht:news_item_title>ชาวบ้านเห็นเงาลึกลับ</ht:news_item_title></ht:news_item></item>
<item><title>football final</title><link>y</link></item>
<item><title>ผีบ้านร้าง</title><link>z</link></item></channel></rss>""".encode()


def test_collect_dedupes_scores_and_survives_a_bad_feed(monkeypatch):
    monkeypatch.setattr(trends, "TRENDS_GEOS", ["TH"])
    monkeypatch.setattr(trends, "NEWS_QUERIES", [])

    def opener(req, timeout=None):
        if "wikimedia" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 404, "x", {}, io.BytesIO(b""))
        return FakeResponse(RSS)
    data = trends.collect(opener)
    assert data["unique"] == 2 and data["errors"] == ["wikipedia-th: HTTPError"]
    top = data["items"][0]
    assert top["title"] == "ผีบ้านร้าง" and top["score"] >= 2 and top["traffic"] == "2000+"
    assert "เงาลึกลับ" in top["context"]


def test_validate_ideas():
    good = {"ideas": [{"title": f"t{i}", "logline_th": "x"} for i in range(6)]}
    assert trends.validate_ideas(good) == []
    assert trends.validate_ideas({"ideas": []})
