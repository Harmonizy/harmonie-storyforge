"""Research for the showrunner: why a video works or not, what is trending, what viewers say.

Gemini is called with the GEMINI_TTS / GEMINI_API_KEY key and falls back across
INSIGHT_MODELS on quota (429) and overload (5xx) errors. Searching the web (trends) uses
Gemini's Google Search tool, which the free tier does not include: when every model refuses,
`InsightUnavailable` tells the caller to do the research another way (Claude Code's own
web search). Standard library only.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
INSIGHT_MODELS = [m.strip() for m in os.environ.get(
    "INSIGHT_MODELS", "gemini-3.5-flash,gemini-3.1-flash-lite,gemini-flash-lite-latest").split(",") if m.strip()]
RETRY_DELAYS = (5, 15)


class InsightUnavailable(Exception):
    """Every model refused (quota, overload, or a feature the plan lacks)."""


def _key() -> str:
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_TTS") or ""


def generate(parts: list[dict], *, search: bool = False, models=None, opener=None) -> tuple[str, str, list[str]]:
    """Run a Gemini prompt. Returns (text, model used, source URLs from search grounding)."""
    key = _key()
    if not key:
        raise InsightUnavailable("no Gemini key (GEMINI_API_KEY or GEMINI_TTS)")
    body: dict = {"contents": [{"parts": parts}]}
    if search:
        body["tools"] = [{"google_search": {}}]
    problems = []
    for model in models or INSIGHT_MODELS:
        req = urllib.request.Request(GEMINI_URL.format(model=model), data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-Goog-Api-Key": key})
        for attempt in range(len(RETRY_DELAYS) + 1):
            try:
                with (opener or urllib.request.urlopen)(req, timeout=300) as resp:
                    data = json.loads(resp.read())
            except urllib.error.HTTPError as e:
                detail = e.read()[:200].decode(errors="replace").replace(key, "***")
                if e.code >= 500 and attempt < len(RETRY_DELAYS):
                    time.sleep(RETRY_DELAYS[attempt])
                    continue
                problems.append(f"{model}: HTTP {e.code} {json_message(detail)}")
                break
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                problems.append(f"{model}: {type(e).__name__}")
                break
            cand = (data.get("candidates") or [{}])[0]
            text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
            if not text.strip():
                problems.append(f"{model}: empty reply")
                break
            chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks", [])
            sources = [c["web"]["uri"] for c in chunks if c.get("web", {}).get("uri")]
            return text.strip(), model, sources
    raise InsightUnavailable(" | ".join(problems) or "no models configured")


def json_message(raw: str) -> str:
    try:
        return json.loads(raw)["error"]["message"][:120]
    except Exception:
        return raw[:120]


VIDEO_PROMPT = """You are a YouTube Shorts retention analyst for a Thai interactive-story channel.
Watch the video{stats_note}. Answer in Thai, concise, with these headings:
1. ฮุก 3 วินาทีแรก — does it stop the scroll, and why
2. จุดที่คนน่าจะเลื่อนผ่าน — timestamps and reasons
3. เสียงพากย์ / ซับ / ภาพ / จังหวะ — what helps, what hurts
4. ทำไมคลิปนี้ถึงได้ผล (หรือไม่ได้ผล) — the main reasons
5. แก้ 3 ข้อที่ได้ผลที่สุดสำหรับตอนต่อไป — concrete, actionable
Finish with one line starting "LESSON:" in Thai: the single most useful lesson for future episodes."""


def analyze_video(url: str, stats: dict | None = None, opener=None) -> dict:
    """Gemini watches a public YouTube video and explains what works and what does not."""
    note = f" (its real stats: {json.dumps(stats, ensure_ascii=False)})" if stats else ""
    text, model, _ = generate([{"file_data": {"file_uri": url}}, {"text": VIDEO_PROMPT.format(stats_note=note)}],
                              opener=opener)
    lesson = next((l.split("LESSON:", 1)[1].strip() for l in text.splitlines() if "LESSON:" in l), "")
    return {"url": url, "model": model, "analysis": text, "lesson": lesson}


TRENDS_PROMPT = """Research what is trending right now for short story videos ({scope}).
Focus on psychological horror, mystery, sci-fi and interactive "you choose" stories on
YouTube Shorts and TikTok. Answer in Thai with:
1. 5 trending themes or formats, each with a one-line example and why it works
2. hooks / opening lines that are performing well
3. 3 concrete ideas StoryForge could use this week (original, no copyrighted characters)
Cite sources."""


def trends(scope: str = "Thailand and worldwide", opener=None) -> dict:
    text, model, sources = generate([{"text": TRENDS_PROMPT.format(scope=scope)}], search=True, opener=opener)
    return {"scope": scope, "model": model, "report": text, "sources": sources}
