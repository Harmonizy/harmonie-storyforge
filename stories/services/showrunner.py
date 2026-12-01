"""AI Showrunner: reads channel performance and decides what the channel does next.

It can (1) continue, pause or complete series, (2) record a concrete lesson in a series'
story bible that the director reads next time, and (3) create new pilot series.
Guardrails in code cap how many series run at once and how many are created per run.
"""
import json
from typing import Literal

from django.conf import settings
from django.utils.text import slugify
from pydantic import BaseModel, Field

from stories.models import Character, Episode, Series
from stories.services import ai, lifecycle

S = Series.Status
LIVE_STATUSES = [S.PILOT, S.VOTING, S.ACTIVE, S.PRODUCING, S.REVIVED]

SYSTEM = (
    "You are the showrunner of a YouTube Shorts channel of interactive, audience-voted story "
    "series (psychological horror and mystery first). You decide from real performance data. "
    "Retention (average view percentage) and votes matter more than raw views. Be decisive but "
    "do not kill a series on one weak episode. New series must be original premises, not "
    "variations of existing ones, and must not use real people or copyrighted characters."
)


class SeriesAction(BaseModel):
    slug: str
    action: Literal["continue", "pause", "complete", "no_change"]
    reason: str
    learning: str = Field(description="One concrete lesson for future episodes of this series, or empty")


class NewCharacter(BaseModel):
    name: str
    personality: str
    appearance: str = Field(description="English, specific enough to draw consistently")


class NewSeries(BaseModel):
    title: str
    genre: Literal["HORROR", "MYSTERY", "SCIFI", "COMEDY", "FANTASY"]
    logline: str = Field(description="Thai, one paragraph")
    world_rules: list[str]
    tone: str
    visual_style: str
    characters: list[NewCharacter]


class ShowrunnerPlan(BaseModel):
    summary: str = Field(description="Thai, 2-4 sentences: what you decided and why")
    actions: list[SeriesAction]
    new_series: list[NewSeries]


def channel_report() -> dict:
    """The data the showrunner sees: every non-completed series with recent episode stats."""
    series = []
    for s in Series.objects.exclude(status=S.COMPLETED).prefetch_related("episodes"):
        eps = []
        for ep in s.episodes.order_by("-number")[:5]:
            snap = ep.snapshots.first()
            eps.append({
                "number": ep.number, "title": ep.title, "status": ep.status,
                "views": ep.views,
                "average_view_percentage": round(snap.average_view_percentage, 1) if snap else None,
                "likes": snap.likes if snap else None,
                "subscribers_gained": snap.subscribers_gained if snap else None,
                "votes": ep.votes.count(),
            })
        series.append({
            "slug": s.slug, "title": s.title, "genre": s.genre, "status": s.status,
            "logline": s.logline, "learnings": s.story_bible.get("learnings", []),
            "recent_episodes": eps,
        })
    return {"series": series, "max_live_series": settings.MAX_ACTIVE_SERIES}


def build_prompt(report: dict) -> str:
    live = sum(1 for s in report["series"] if s["status"] in LIVE_STATUSES)
    room = max(0, min(settings.NEW_SERIES_PER_RUN, settings.MAX_ACTIVE_SERIES - live))
    return (
        "Channel performance data (JSON):\n"
        + json.dumps(report, ensure_ascii=False, indent=2)
        + f"\n\nGive one action per series. You may propose at most {room} new series "
        "(0 means propose none). 'pause' is for series that keep failing to hold viewers; "
        "'complete' is for series whose story has reached a natural ending."
    )


def _unique_slug(title: str) -> str:
    base = slugify(title) or "series"
    slug, n = base, 2
    while Series.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def apply_plan(plan: ShowrunnerPlan) -> list[str]:
    report = []
    for a in plan.actions:
        s = Series.objects.filter(slug=a.slug).first()
        if not s:
            continue
        if a.learning.strip():
            learnings = (s.story_bible.get("learnings") or []) + [a.learning.strip()]
            s.story_bible["learnings"] = learnings[-10:]
            s.save(update_fields=["story_bible"])
        target = {"pause": S.DORMANT, "complete": S.COMPLETED}.get(a.action)
        if not target:
            continue
        last = s.latest_episode()
        if last and last.status == Episode.Status.PUBLISHED:
            report.append(f"showrunner: {s} {a.action} postponed (voting still open)")
            continue
        try:
            lifecycle.transition(s, target)
            report.append(f"showrunner: {s} -> {target} ({a.reason})")
        except lifecycle.InvalidTransition:
            report.append(f"showrunner: {s} {a.action} skipped (not allowed from {s.status})")

    live = Series.objects.filter(status__in=LIVE_STATUSES).count()
    room = max(0, min(settings.NEW_SERIES_PER_RUN, settings.MAX_ACTIVE_SERIES - live))
    for ns in plan.new_series[:room]:
        s = Series.objects.create(
            title=ns.title, slug=_unique_slug(ns.title), genre=ns.genre, logline=ns.logline,
            story_bible={"rules": ns.world_rules, "tone": ns.tone, "visual_style": ns.visual_style,
                         "created_by": "showrunner"},
        )
        for c in ns.characters:
            Character.objects.create(series=s, name=c.name, personality=c.personality, appearance=c.appearance)
        report.append(f"showrunner: new series {s}")
    return report


def review_channel(client=None) -> tuple[list[str], str]:
    plan, _ = ai.call_structured(ShowrunnerPlan, SYSTEM, build_prompt(channel_report()),
                                 purpose="showrunner", client=client)
    return apply_plan(plan), plan.summary
