"""AI Quality Gate: a second Claude call reviews each draft before it can be auto-approved."""
import json

from django.conf import settings
from pydantic import BaseModel, Field

from stories.models import Episode
from stories.services import ai, publishing

SYSTEM = (
    "You are a strict script editor for a YouTube Shorts channel. You decide whether an AI-written "
    "episode is good enough to publish without a human. Reject anything that: contradicts the story "
    "bible or earlier events; repeats the previous episode's structure or lines; contains gore, "
    "sexual content, self-harm instructions, real people or copyrighted characters; has unnatural "
    "Thai; or has choices that are not clearly different. When unsure, reject."
)


class Scores(BaseModel):
    originality: int = Field(description="1-10")
    consistency: int = Field(description="1-10")
    hook: int = Field(description="1-10, how strongly the opening and cliffhanger grab a viewer")
    thai_quality: int = Field(description="1-10")


class Review(BaseModel):
    approved: bool
    scores: Scores
    issues: list[str]


def build_prompt(ep: Episode) -> str:
    prev = ep.series.episodes.filter(number=ep.number - 1).first()
    draft = {
        "title": ep.title,
        "continues_from_choice": ep.continues_from.text if ep.continues_from else None,
        "scenes": [{"narration": s.narration, "visual_prompt": s.visual_prompt} for s in ep.scenes.all()],
        "choices": [{"label": c.label, "text": c.text} for c in ep.choices.all()],
    }
    return "\n\n".join([
        f"Series: {ep.series.title}\nPremise: {ep.series.logline}",
        "Story bible:\n" + json.dumps(ep.series.story_bible, ensure_ascii=False, indent=2),
        f"Previous episode script:\n{prev.script}" if prev else "This is the pilot.",
        "Draft to review:\n" + json.dumps(draft, ensure_ascii=False, indent=2),
    ])


def review(ep: Episode, client=None) -> Review:
    result, _ = ai.call_structured(Review, SYSTEM, build_prompt(ep), purpose="quality", episode=ep, client=client)
    ep.quality_review = result.model_dump()
    ep.save(update_fields=["quality_review"])
    return result


def passes(r: Review) -> bool:
    lowest = min(r.scores.originality, r.scores.consistency, r.scores.hook, r.scores.thai_quality)
    return r.approved and lowest >= settings.QUALITY_MIN_SCORE


def review_and_maybe_approve(ep: Episode, client=None) -> str:
    try:
        r = review(ep, client=client)
    except ai.AIError as e:
        return f"quality: {ep} review failed ({e}); left for a human"
    if passes(r):
        publishing.approve(ep)
        return f"quality: {ep} auto-approved"
    return f"quality: {ep} needs a human ({'; '.join(r.issues[:3]) or 'scores below threshold'})"
