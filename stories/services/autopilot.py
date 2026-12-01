"""Autopilot: runs the whole channel without a human, within hard limits.

settings.AUTONOMY:
  "assist" - AI writes drafts and gives a quality review; a human approves and publishes.
  "full"   - drafts that pass the AI quality gate are approved, rendered and uploaded.
settings.AUTOPILOT_ENABLED is the kill switch for everything here.
"""
import json
import logging
import shlex
import subprocess
from datetime import datetime, time, timedelta
from pathlib import Path

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from stories.models import AgentRun, CostLog, Episode
from stories.services import automation, quality, render, showrunner, windsor, youtube

log = logging.getLogger(__name__)
SLOT_TIMES = [time(12, 0), time(18, 0), time(21, 0)]


def cost_today():
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return CostLog.objects.filter(created_at__gte=start).aggregate(t=Sum("amount_thb"))["t"] or 0


def over_budget() -> bool:
    return cost_today() >= settings.DAILY_COST_LIMIT_THB


def next_free_slot(now=None) -> datetime:
    """The next 12:00 / 18:00 / 21:00 slot at least 30 minutes away with no episode in it."""
    now = now or timezone.localtime()
    taken = set(
        Episode.objects.filter(published_at__gte=now - timedelta(hours=1)).values_list("published_at", flat=True)
    )
    day = now.date()
    for _ in range(14):
        for t in SLOT_TIMES:
            slot = timezone.make_aware(datetime.combine(day, t))
            if slot >= now + timedelta(minutes=30) and slot not in taken:
                return slot
        day += timedelta(days=1)
    raise RuntimeError("no free slot in the next two weeks")


def render_episode(ep: Episode) -> str:
    """Run settings.RENDER_COMMAND with {manifest} and {output} filled in. Returns the MP4 path."""
    out_dir = Path(settings.MEDIA_ROOT)
    (out_dir / "manifests").mkdir(parents=True, exist_ok=True)
    (out_dir / "videos").mkdir(parents=True, exist_ok=True)
    manifest = out_dir / "manifests" / f"{ep.pk}.json"
    output = out_dir / "videos" / f"{ep.series.slug}-ep{ep.number:02d}.mp4"
    manifest.write_text(json.dumps(render.build_manifest(ep), ensure_ascii=False), encoding="utf-8")
    cmd = [part.format(manifest=manifest, output=output) for part in shlex.split(settings.RENDER_COMMAND)]
    subprocess.run(cmd, check=True, timeout=settings.RENDER_TIMEOUT_SECONDS, capture_output=True)
    if not output.exists():
        raise RuntimeError(f"render finished but {output} was not created")
    ep.video_file = str(output)
    ep.save(update_fields=["video_file"])
    return str(output)


def render_and_publish() -> list[str]:
    if not settings.RENDER_COMMAND:
        n = Episode.objects.filter(status=Episode.Status.APPROVED).count()
        return [f"publish: {n} approved episode(s) waiting; RENDER_COMMAND is not set"] if n else []
    report = []
    for ep in Episode.objects.filter(status=Episode.Status.APPROVED).select_related("series"):
        try:
            path = ep.video_file or render_episode(ep)
            slot = next_free_slot()
            vid = youtube.upload_episode(ep, path, publish_at=slot)
            report.append(f"publish: {ep} uploaded ({vid}), goes live {timezone.localtime(slot):%d/%m %H:%M}")
        except Exception as e:  # keep going with the other episodes
            log.exception("publish failed for %s", ep)
            report.append(f"publish: {ep} FAILED ({type(e).__name__}: {e})")
    return report


def collect_feedback() -> list[str]:
    """Analytics + comment votes. Safe to run often (every 30 minutes)."""
    report = []
    if windsor.is_configured():
        try:
            report += windsor.sync_video_stats()
            if settings.COMMENT_VOTES == "windsor":
                report += windsor.import_comment_votes()
        except windsor.WindsorError as e:
            report.append(f"windsor: FAILED {e}")
    if settings.COMMENT_VOTES == "youtube":
        for ep in Episode.objects.filter(status=Episode.Status.PUBLISHED).exclude(youtube_video_id=""):
            n = youtube.import_comment_votes(ep)
            if n:
                report.append(f"youtube: {ep} {n} comment votes")
    return report


def _step(report: list[str], name: str, fn):
    try:
        report += fn()
    except Exception as e:
        log.exception("autopilot step %s failed", name)
        report.append(f"{name}: FAILED ({type(e).__name__}: {e})")


def run(client=None) -> AgentRun:
    """The daily autopilot run. Every step is guarded so one failure does not stop the rest."""
    if not settings.AUTOPILOT_ENABLED:
        return AgentRun.objects.create(kind="autopilot", summary="autopilot is disabled (AUTOPILOT_ENABLED=0)")
    report, data = [], {"autonomy": settings.AUTONOMY}

    _step(report, "feedback", collect_feedback)
    _step(report, "votes", lambda: automation.close_due_votes() + automation.revive_requested())

    def plan():
        if over_budget():
            return ["showrunner: skipped, daily cost limit reached"]
        lines, summary = showrunner.review_channel(client=client)
        data["showrunner_summary"] = summary
        return lines + [f"showrunner: {summary}"]

    _step(report, "showrunner", plan)

    def produce():
        if over_budget():
            return ["director: skipped, daily cost limit reached"]
        return automation.produce_episodes(client=client)

    _step(report, "director", produce)

    def review_drafts():
        lines = []
        for ep in Episode.objects.filter(status=Episode.Status.DRAFT, quality_review={}):
            if over_budget():
                lines.append("quality: stopped, daily cost limit reached")
                break
            if settings.AUTONOMY == "full":
                lines.append(quality.review_and_maybe_approve(ep, client=client))
            else:
                r = quality.review(ep, client=client)
                lines.append(f"quality: {ep} reviewed ({'pass' if quality.passes(r) else 'issues'}), waiting for a human")
        return lines

    _step(report, "quality", review_drafts)
    if settings.AUTONOMY == "full":
        _step(report, "publish", render_and_publish)

    data["cost_today_thb"] = str(cost_today())
    ok = not any("FAILED" in line for line in report)
    return AgentRun.objects.create(kind="autopilot", summary="\n".join(report) or "nothing to do", data=data, ok=ok)
