"""Windsor.ai connector: YouTube analytics and comments for the autopilot.

Docs: https://windsor.ai/api-documentation/  (field IDs: https://connectors.windsor.ai/youtube/fields)
The Connectors API accepts the key only as the `api_key` query parameter, so request URLs
contain the secret: never log a URL or a raw requests exception from this module.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone as dt_timezone

import requests
from django.conf import settings
from django.utils import timezone

from stories.models import AnalyticsSnapshot, Episode, Vote
from stories.services import voting

BASE_URL = "https://connectors.windsor.ai"

VIDEO_FIELDS = [
    "date", "video", "views", "estimated_minutes_watched", "average_view_duration",
    "average_view_percentage", "likes", "comments", "shares", "subscribers_gained",
]
COMMENT_FIELDS = ["comment_id", "comment_video_id", "comment_text", "comment_author", "comment_published_at"]


class WindsorError(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.WINDSOR_API_KEY)


def query(connector: str, fields: list[str], *, date_from=None, date_to=None, date_preset=None,
          session=None) -> list[dict]:
    if not is_configured():
        raise WindsorError("WINDSOR_API_KEY is not set")
    params = {"api_key": settings.WINDSOR_API_KEY, "fields": ",".join(fields)}
    if date_preset:
        params["date_preset"] = date_preset
    if date_from:
        params["date_from"] = str(date_from)
    if date_to:
        params["date_to"] = str(date_to)
    if settings.WINDSOR_YOUTUBE_ACCOUNT:
        params["select_accounts"] = settings.WINDSOR_YOUTUBE_ACCOUNT
    try:
        resp = (session or requests).get(
            f"{BASE_URL}/{connector}", params=params, headers={"User-Agent": "Windsor/1.0"}, timeout=120
        )
    except requests.RequestException as e:
        # str(e) would include the URL with the key in it.
        raise WindsorError(f"network error talking to Windsor.ai ({type(e).__name__})") from None
    try:
        body = resp.json()
    except ValueError:
        raise WindsorError(f"Windsor.ai returned HTTP {resp.status_code} with a non-JSON body") from None
    if resp.status_code != 200 or (isinstance(body, dict) and body.get("error")):
        err = body.get("error") if isinstance(body, dict) else None
        msg = str((err.get("message") if isinstance(err, dict) else err) or "unknown error")
        # Windsor.ai echoes the key in some error messages ("Please check the API key used: <key>").
        msg = msg.replace(settings.WINDSOR_API_KEY, "***")
        raise WindsorError(f"Windsor.ai HTTP {resp.status_code}: {msg}")
    return body.get("data", []) if isinstance(body, dict) else body


def _num(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _tracked_episodes(days=60):
    since = timezone.now() - timedelta(days=days)
    return {
        ep.youtube_video_id: ep
        for ep in Episode.objects.filter(published_at__gte=since, published_at__lte=timezone.now())
        .exclude(youtube_video_id="")
    }


def sync_video_stats(session=None) -> list[str]:
    """Pull per-video daily stats, store today's totals per episode and update Episode.views."""
    episodes = _tracked_episodes()
    if not episodes:
        return ["windsor: no published videos to sync"]
    date_from = min(ep.published_at for ep in episodes.values()).date()
    rows = query("youtube", VIDEO_FIELDS, date_from=date_from, date_to=timezone.localdate(), session=session)

    totals = defaultdict(lambda: defaultdict(float))
    for r in rows:
        vid = r.get("video")
        if vid not in episodes:
            continue
        t = totals[vid]
        views = _num(r.get("views"))
        for f in ("views", "estimated_minutes_watched", "likes", "comments", "shares", "subscribers_gained"):
            t[f] += _num(r.get(f))
        # Duration and percentage are averages: weight them by views to combine days.
        t["_dur"] += _num(r.get("average_view_duration")) * views
        t["_pct"] += _num(r.get("average_view_percentage")) * views

    today = timezone.localdate()
    report = []
    for vid, t in totals.items():
        ep = episodes[vid]
        views = int(t["views"])
        AnalyticsSnapshot.objects.update_or_create(
            episode=ep, date=today,
            defaults=dict(
                views=views, minutes_watched=t["estimated_minutes_watched"],
                average_view_duration=t["_dur"] / views if views else 0,
                average_view_percentage=t["_pct"] / views if views else 0,
                likes=int(t["likes"]), comments=int(t["comments"]), shares=int(t["shares"]),
                subscribers_gained=int(t["subscribers_gained"]),
            ),
        )
        Episode.objects.filter(pk=ep.pk).update(views=views)
        report.append(f"windsor: {ep} {views} views")
    return report or ["windsor: no rows for tracked videos yet"]


def import_comment_votes(session=None) -> list[str]:
    """Count comments on episodes with open voting as votes.

    Windsor.ai exposes the commenter's display name, not their channel ID, so one display
    name is one voter. Two people with the same name count once; that is acceptable for
    choosing a story direction but not for anything that needs exact counts.
    """
    open_eps = {
        ep.youtube_video_id: ep
        for ep in Episode.objects.filter(status=Episode.Status.PUBLISHED, published_at__lte=timezone.now())
        .exclude(youtube_video_id="")
    }
    if not open_eps:
        return []
    date_from = min(ep.published_at for ep in open_eps.values()).date()
    rows = query("youtube", COMMENT_FIELDS, date_from=date_from, date_to=timezone.localdate(), session=session)
    counted = defaultdict(int)
    for r in rows:
        ep = open_eps.get(r.get("comment_video_id"))
        author = (r.get("comment_author") or "").strip()
        if not ep or not author:
            continue
        cast_at = _parse_ts(r.get("comment_published_at"))
        if voting.record_vote(ep, f"yt-name:{author}", r.get("comment_text") or "", Vote.Source.YOUTUBE_COMMENT, cast_at):
            counted[ep] += 1
    return [f"windsor: {ep} {n} comment votes" for ep, n in counted.items()]


def _parse_ts(value):
    if not value:
        return timezone.now()
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return timezone.now()
    return dt if timezone.is_aware(dt) else timezone.make_aware(dt, dt_timezone.utc)
