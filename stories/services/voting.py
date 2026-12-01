"""Vote Decision Engine.

Rules live here in plain code (not in the AI) so they are predictable and testable:
- one vote per viewer per episode; a later vote replaces an earlier one
- votes after the closing time are ignored
- below MIN_VOTES there is no decision (the series may go dormant instead)
- ties are broken by whichever tied choice reached its final count first
"""
import re
from dataclasses import dataclass, field

from django.db import transaction
from django.utils import timezone

from stories.models import Choice, Episode, Vote

MIN_VOTES = 10

# Matches a choice letter written on its own, e.g. "A", "เลือก B", "c!", "ตอบ (C)".
# The letter must not be part of a longer English word ("Apple" does not count as A).
_CHOICE_RE = re.compile(r"(?<![A-Za-z])([A-Za-z])(?![A-Za-z])")


def parse_choice(text: str, valid_labels: set[str]) -> str | None:
    """Return the single choice label in `text`, or None if there is none or it is ambiguous."""
    found = {m.upper() for m in _CHOICE_RE.findall(text or "")}
    found &= valid_labels
    if len(found) == 1:
        return found.pop()
    return None


def record_vote(episode: Episode, voter_id: str, text: str, source: str, cast_at=None) -> Vote | None:
    """Parse a comment/website vote and store it. Returns the Vote, or None if not counted."""
    cast_at = cast_at or timezone.now()
    if episode.voting_closes_at and cast_at > episode.voting_closes_at:
        return None

    labels = set(episode.choices.values_list("label", flat=True))
    label = parse_choice(text, labels)
    if label is None:
        return None
    choice = episode.choices.get(label=label)

    existing = Vote.objects.filter(episode=episode, voter_id=voter_id).first()
    if existing and existing.cast_at > cast_at:
        return existing  # an older comment arriving late must not override a newer one
    vote, _ = Vote.objects.update_or_create(
        episode=episode,
        voter_id=voter_id,
        defaults={"choice": choice, "source": source, "raw_text": text, "cast_at": cast_at},
    )
    return vote


@dataclass
class Decision:
    total: int
    counts: dict[str, int] = field(default_factory=dict)
    winner: Choice | None = None
    tie_broken: bool = False

    @property
    def winner_share(self) -> float:
        if not self.winner or not self.total:
            return 0.0
        return self.counts[self.winner.label] / self.total


def tally(episode: Episode, min_votes: int = MIN_VOTES) -> Decision:
    choices = list(episode.choices.all())
    votes = list(episode.votes.order_by("cast_at", "id"))
    counts = {c.label: 0 for c in choices}
    reached_at = {}  # label -> index of the vote that gave it its final count
    for i, v in enumerate(votes):
        counts[v.choice.label] += 1
        reached_at[v.choice.label] = i

    decision = Decision(total=len(votes), counts=counts)
    if decision.total < min_votes:
        return decision

    top = max(counts.values())
    leaders = [c for c in choices if counts[c.label] == top]
    if len(leaders) > 1:
        leaders.sort(key=lambda c: reached_at[c.label])
        decision.tie_broken = True
    decision.winner = leaders[0]
    return decision


@transaction.atomic
def close_voting(episode: Episode, min_votes: int = MIN_VOTES) -> Decision:
    """Close voting on an episode and record the outcome in the series' story state."""
    decision = tally(episode, min_votes)
    episode.status = Episode.Status.VOTING_CLOSED
    episode.save(update_fields=["status"])

    series = episode.series
    history = series.story_state.setdefault("decisions", [])
    history.append(
        {
            "episode": episode.number,
            "winner": decision.winner.label if decision.winner else None,
            "winner_text": decision.winner.text if decision.winner else None,
            "counts": decision.counts,
        }
    )
    series.save(update_fields=["story_state"])
    return decision
