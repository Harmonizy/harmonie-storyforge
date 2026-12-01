"""Daily publishing plan: picks which series fills each of the three daily slots."""
from dataclasses import dataclass
from datetime import time

from django.db.models import Count

from stories.models import Series

S = Series.Status


@dataclass
class Slot:
    name: str
    at: time
    series: Series | None


def _by_engagement(qs):
    return qs.annotate(n_votes=Count("episodes__votes")).order_by("-n_votes", "created_at")


def plan_day() -> list[Slot]:
    """Fill the Discovery (12:00), Continuation (18:00) and Prime (21:00) slots.

    - Prime: the series with the most votes that is ready for its next episode
    - Continuation: the next most engaged ready series
    - Discovery: the oldest pilot that has not been tested yet
    A series appears in at most one slot per day. Empty slots stay None (better to
    publish nothing than to fill a slot with low-quality filler).
    """
    ready = list(_by_engagement(Series.objects.filter(status__in=[S.PRODUCING, S.REVIVED])))
    pilots = list(Series.objects.filter(status=S.PILOT, episodes__isnull=True).order_by("created_at"))

    prime = ready[0] if ready else None
    continuation = ready[1] if len(ready) > 1 else None
    discovery = pilots[0] if pilots else None

    return [
        Slot("Discovery", time(12, 0), discovery),
        Slot("Continuation", time(18, 0), continuation),
        Slot("Prime", time(21, 0), prime),
    ]
