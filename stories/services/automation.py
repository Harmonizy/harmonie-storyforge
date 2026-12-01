"""The automation loop. Each function is safe to run repeatedly (idempotent)."""
import logging

from django.conf import settings
from django.utils import timezone

from stories.models import Episode, Series
from stories.services import director, lifecycle, voting, youtube

log = logging.getLogger(__name__)
S = Series.Status


def close_due_votes() -> list[str]:
    """Close voting windows that ended, then decide what each VOTING series does next."""
    report = []
    due = Episode.objects.filter(
        status=Episode.Status.PUBLISHED, voting_closes_at__lte=timezone.now()
    ).select_related("series")
    for ep in due:
        youtube.import_comment_votes(ep)  # no-op unless comment voting is enabled
        d = voting.close_voting(ep)
        winner = f"{d.winner.label}. {d.winner.text}" if d.winner else "no decision"
        report.append(f"{ep}: {d.total} votes, {winner}")

    # Evaluate every VOTING series whose latest episode is closed. Doing this as a separate
    # pass means a series that was "too early to judge" gets re-checked on the next run.
    for series in Series.objects.filter(status=S.VOTING):
        last = series.latest_episode()
        if not last or last.status != Episode.Status.VOTING_CLOSED:
            continue
        decision = (series.story_state.get("decisions") or [{}])[-1]
        votes = sum((decision.get("counts") or {}).values())
        new = lifecycle.evaluate_after_voting(
            series, views=last.views, votes=votes, has_winner=bool(decision.get("winner"))
        )
        report.append(f"{series}: -> {new}")
    return report


def revive_requested() -> list[str]:
    report = []
    for series in Series.objects.filter(status=S.DORMANT):
        n = series.interests.filter(created_at__gte=series.status_changed_at).count()
        if lifecycle.maybe_revive(series, n, threshold=settings.REVIVE_THRESHOLD):
            report.append(f"{series}: revived ({n} requests)")
    return report


def series_needing_episode():
    """Series the AI should write for now: ready series and untested pilots."""
    ready = Series.objects.filter(status__in=[S.PRODUCING, S.REVIVED])
    pilots = Series.objects.filter(status=S.PILOT, episodes__isnull=True)
    return list(ready) + list(pilots)


def produce_episodes(client=None, limit=None) -> list[str]:
    """Write draft episodes, at most `limit` (default settings.DAILY_EPISODE_LIMIT) per run."""
    limit = settings.DAILY_EPISODE_LIMIT if limit is None else limit
    report = []
    for series in series_needing_episode()[:limit]:
        try:
            ep = director.generate_next_episode(series, client=client)
            report.append(f"{series}: drafted {ep}")
        except director.GenerationError as e:
            log.warning("generation failed for %s: %s", series, e)
            report.append(f"{series}: FAILED {e}")
    return report
