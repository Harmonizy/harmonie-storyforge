"""Free text-AI router: Gemini, Groq and OpenRouter (free models only), with fallback.

The repetitive text work (drafting episodes, digesting comments, picking trend ideas) runs
here instead of in Claude, to save the Claude Pro quota. Each task has its own provider order;
a provider that is out of quota, overloaded or unconfigured is skipped. Standard library only.

Keys: Gemini from GEMINI_API_KEY / GEMINI_TTS. Groq and OpenRouter keys are injected by the
environment's network proxy (saved there as network secrets), so no variable holds them; set
LLM_PROVIDERS to choose which providers to try.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODELS = {
    "gemini": [m.strip() for m in os.environ.get(
        "LLM_GEMINI_MODELS", "gemini-3.5-flash,gemini-3.1-flash-lite,gemini-flash-lite-latest").split(",") if m.strip()],
    "groq": [m.strip() for m in os.environ.get(
        "LLM_GROQ_MODELS", "openai/gpt-oss-120b,qwen/qwen3.8-27b").split(",") if m.strip()],
    # Free models only: the OpenRouter key has a spending limit, never call a paid model.
    "openrouter": [m.strip() for m in os.environ.get(
        "LLM_OPENROUTER_MODELS", "google/gemma-4-31b-it:free,nvidia/nemotron-3-ultra-550b-a55b:free").split(",")
        if m.strip().endswith(":free")],
}
# Which providers to try, in order, per kind of task.
ROUTES = {
    "write": ["gemini", "groq", "openrouter"],      # drafting episodes: Thai quality first
    "digest": ["groq", "gemini", "openrouter"],     # summaries, classification, trend picking
}
RETRY_DELAYS = (4, 10)


class LLMUnavailable(Exception):
    pass


def enabled_providers() -> list[str]:
    allowed = [p.strip() for p in os.environ.get("LLM_PROVIDERS", "gemini,groq,openrouter").split(",") if p.strip()]
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_TTS")):
        allowed = [p for p in allowed if p != "gemini"]
    return allowed


def _post(url: str, body: dict, headers: dict, opener=None) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "storyforge/1.0", **headers})
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            with (opener or urllib.request.urlopen)(req, timeout=300) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code >= 500 and attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
                continue
            detail = e.read()[:200].decode(errors="replace")
            for secret in (os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_TTS")):
                if secret:
                    detail = detail.replace(secret, "***")
            raise LLMUnavailable(f"HTTP {e.code} {detail[:120]}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise LLMUnavailable(type(e).__name__) from None
    raise LLMUnavailable("no response")


def _call(provider: str, model: str, system: str, prompt: str, json_mode: bool, opener=None) -> str:
    if provider == "gemini":
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"parts": [{"text": prompt}]}]}
        if json_mode:
            body["generationConfig"] = {"responseMimeType": "application/json"}
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_TTS") or ""
        data = _post(GEMINI_URL.format(model=model), body, {"X-Goog-Api-Key": key}, opener)
        parts = ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts)
    url = GROQ_URL if provider == "groq" else OPENROUTER_URL
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "temperature": 0.8}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": "Bearer proxy-injected"}  # the network proxy replaces it with the saved key
    if provider == "openrouter":
        headers["X-Title"] = "StoryForge"
    data = _post(url, body, headers, opener)
    return ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""


def parse_json(text: str):
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=0)
    return json.loads(text[start:])


def generate(task: str, system: str, prompt: str, *, json_mode: bool = False, validate=None,
             opener=None) -> tuple[object, str]:
    """Run `prompt` on the first provider/model for `task` that answers (and passes `validate`).

    Returns (text or parsed JSON, "provider/model"). `validate(result)` returns a list of problems;
    a result with problems counts as a failure and the next model is tried.
    """
    problems = []
    enabled = enabled_providers()
    for provider in [p for p in ROUTES.get(task, ROUTES["digest"]) if p in enabled]:
        for model in MODELS.get(provider, []):
            try:
                text = _call(provider, model, system, prompt, json_mode, opener)
            except LLMUnavailable as e:
                problems.append(f"{provider}/{model}: {e}")
                if str(e).startswith(("HTTP 401", "HTTP 403")):
                    break  # key problem: this provider's other models will fail too
                continue  # 429 / 5xx are per model: try the next one
            try:
                result = parse_json(text) if json_mode else text.strip()
            except ValueError:
                problems.append(f"{provider}/{model}: reply was not JSON")
                continue
            issues = validate(result) if validate else ([] if result else ["empty reply"])
            if issues:
                problems.append(f"{provider}/{model}: " + "; ".join(issues[:3]))
                continue
            return result, f"{provider}/{model}"
    raise LLMUnavailable(" | ".join(problems) or "no provider enabled")
