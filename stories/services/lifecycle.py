"""Story Evolution Engine: series lifecycle state machine and health evaluation."""
from dataclasses import dataclass

from django.utils import timezone

from stories.models import Series

S = Series.Status

ALLOWED_TRANSITIONS = {
    S.PILOT: {S.VOTING, S.DORMANT},
    S.VOTING: {S.PRODUCING, S.DORMANT, S.COMPLETED},
    S.PRODUCING: {S.ACTIVE},
    S.ACTIVE: {S.VOTING, S.DORMANT, S.COMPLETED},
    S.DORMANT: {S.REVIVED},
    S.REVIVED: {S.PRODUCING},
    S.COMPLETED: set(),
}


class InvalidTransition(Exception):
    pass


def transition(series: Series, new_status: str) -> Series:
    if new_status not in ALLOWED_TRANSITIONS[S(series.status)]:
        raise InvalidTransition(f"{series.status} -> {new_status} is not allowed")
    series.status = new_status
    series.status_changed_at = timezone.now()
    series.save(update_fields=["status", "status_changed_at"])
    return series


@dataclass
class HealthThresholds:
    # Don't judge a series on day one: recommendations can arrive later.
    min_age_hours: int = 48
    min_views: int = 500
    min_votes: int = 10


def is_healthy(views: int, votes: int, t: HealthThresholds = HealthThresholds()) -> bool:
    """A series is worth continuing if people either watch it or vote on it."""
    return views >= t.min_views or votes >= t.min_votes


def evaluate_after_voting(series: Series, views: int, votes: int, has_winner: bool,
                          t: HealthThresholds = HealthThresholds()) -> str:
    """Decide what happens to a series in VOTING once its voting window closed.

    Returns the new status (and applies it), or the unchanged status if it is too early.
    """
    age_hours = (timezone.now() - series.status_changed_at).total_seconds() / 3600
    if age_hours < t.min_age_hours:
        return series.status
    if has_winner and is_healthy(views, votes, t):
        transition(series, S.PRODUCING)
    else:
        transition(series, S.DORMANT)
    return series.status


def maybe_revive(series: Series, new_votes_since_dormant: int, threshold: int = 20) -> bool:
    """Bring a dormant series back when enough new interest arrives on old episodes."""
    if series.status == S.DORMANT and new_votes_since_dormant >= threshold:
        transition(series, S.REVIVED)
        return True
    return False
