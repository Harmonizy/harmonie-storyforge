"""AI Story Director: asks Claude for the next episode and stores it as a DRAFT.

Nothing generated here is published automatically: a human approves each episode in the
studio dashboard first.
"""
from decimal import Decimal

import anthropic
from django.conf import settings
from django.db import transaction
from pydantic import BaseModel, Field

from stories.models import Choice, CostLog, Episode, Scene, Series
from stories.services import lifecycle
from stories.services.prompts import SYSTEM_PROMPT, build_next_episode_prompt

MODEL = "claude-opus-5-5"
# USD per million tokens for MODEL (input, output); used only for the cost log.
PRICE_PER_MTOK = (Decimal("4"), Decimal("20"))


class SceneOut(BaseModel):
    narration: str
    visual_prompt: str
    duration_seconds: float = Field(description="Seconds this scene stays on screen, 3-12")


class ChoiceOut(BaseModel):
    label: str = Field(description="A, B or C")
    text: str


class EpisodeOut(BaseModel):
    title: str
    scenes: list[SceneOut]
    choices: list[ChoiceOut]
    character_updates: list[str] = Field(
        description="Names of characters who died in this episode (empty if none)"
    )


class GenerationError(Exception):
    pass


def _client():
    return anthropic.Anthropic()


def _validate(out: EpisodeOut):
    labels = sorted(c.label.strip().upper() for c in out.choices)
    if labels != ["A", "B", "C"]:
        raise GenerationError(f"expected choices A, B, C, got {labels}")
    if not 3 <= len(out.scenes) <= 20:
        raise GenerationError(f"unexpected scene count {len(out.scenes)}")


def generate_next_episode(series: Series, client=None) -> Episode:
    """Generate the next episode of `series` and save it as a DRAFT."""
    client = client or _client()
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_next_episode_prompt(series)}],
        output_config={"effort": "high"},
        output_format=EpisodeOut,
        # If the safety classifier declines, the API retries on a fallback model
        # inside the same call instead of failing.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise GenerationError("model declined to write this episode; review the story bible")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise GenerationError(f"incomplete response (stop_reason={response.stop_reason})")
    out: EpisodeOut = response.parsed_output
    _validate(out)
    return _save(series, out, response.usage)


@transaction.atomic
def _save(series: Series, out: EpisodeOut, usage) -> Episode:
    last = series.latest_episode()
    continues_from = None
    if last:
        winner = (series.story_state.get("decisions") or [{}])[-1].get("winner")
        continues_from = last.choices.filter(label=winner).first() if winner else None

    ep = Episode.objects.create(
        series=series,
        number=(last.number + 1) if last else 1,
        title=out.title,
        script="\n\n".join(s.narration for s in out.scenes),
        continues_from=continues_from,
    )
    for i, s in enumerate(out.scenes, start=1):
        Scene.objects.create(
            episode=ep, order=i, narration=s.narration, visual_prompt=s.visual_prompt,
            duration_seconds=max(3.0, min(12.0, s.duration_seconds)),
        )
    for c in out.choices:
        Choice.objects.create(episode=ep, label=c.label.strip().upper(), text=c.text)
    if out.character_updates:
        series.characters.filter(name__in=out.character_updates).update(is_alive=False)

    in_price, out_price = PRICE_PER_MTOK
    usd = (Decimal(usage.input_tokens) * in_price + Decimal(usage.output_tokens) * out_price) / Decimal(1_000_000)
    CostLog.objects.create(
        episode=ep, provider="claude", amount_thb=(usd * Decimal(str(settings.USD_TO_THB))).quantize(Decimal("0.01")),
        note=f"{usage.input_tokens} in / {usage.output_tokens} out tokens",
    )

    # Move the series along: REVIVED -> PRODUCING -> ACTIVE. Pilots stay PILOT until published.
    if series.status == Series.Status.REVIVED:
        lifecycle.transition(series, Series.Status.PRODUCING)
    if series.status == Series.Status.PRODUCING:
        lifecycle.transition(series, Series.Status.ACTIVE)
    return ep
