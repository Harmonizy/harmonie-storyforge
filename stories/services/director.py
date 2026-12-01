"""AI Story Director: asks Claude for the next episode and stores it as a DRAFT.

A draft is published only after approval: by a human in the studio, or, when
settings.AUTONOMY == "full", by the AI quality gate (stories/services/quality.py).
"""
from django.db import transaction
from pydantic import BaseModel, Field

from stories.models import Choice, Episode, Scene, Series
from stories.services import ai, lifecycle
from stories.services.prompts import SYSTEM_PROMPT, build_next_episode_prompt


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


def _validate(out: EpisodeOut):
    labels = sorted(c.label.strip().upper() for c in out.choices)
    if labels != ["A", "B", "C"]:
        raise GenerationError(f"expected choices A, B, C, got {labels}")
    if not 3 <= len(out.scenes) <= 20:
        raise GenerationError(f"unexpected scene count {len(out.scenes)}")


def generate_next_episode(series: Series, client=None) -> Episode:
    """Generate the next episode of `series` and save it as a DRAFT."""
    try:
        out, cost = ai.call_structured(
            EpisodeOut, SYSTEM_PROMPT, build_next_episode_prompt(series),
            purpose="director", client=client,
        )
    except ai.AIError as e:
        raise GenerationError(str(e)) from e
    _validate(out)
    ep = _save(series, out)
    cost.episode = ep
    cost.save(update_fields=["episode"])
    return ep


@transaction.atomic
def _save(series: Series, out: EpisodeOut) -> Episode:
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

    # Move the series along: REVIVED -> PRODUCING -> ACTIVE. Pilots stay PILOT until published.
    if series.status == Series.Status.REVIVED:
        lifecycle.transition(series, Series.Status.PRODUCING)
    if series.status == Series.Status.PRODUCING:
        lifecycle.transition(series, Series.Status.ACTIVE)
    return ep
