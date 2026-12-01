"""Human approval and publishing of episodes."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from stories.models import Episode, Series
from stories.services import lifecycle


class PublishError(Exception):
    pass


def approve(episode: Episode) -> Episode:
    if episode.status != Episode.Status.DRAFT:
        raise PublishError(f"{episode} is {episode.status}, only drafts can be approved")
    if episode.choices.count() < 2:
        raise PublishError(f"{episode} needs at least two choices before it can be approved")
    episode.status = Episode.Status.APPROVED
    episode.save(update_fields=["status"])
    return episode


@transaction.atomic
def mark_published(episode: Episode, youtube_video_id: str = "", published_at=None) -> Episode:
    """Record that an approved episode went live and open its voting window."""
    if episode.status != Episode.Status.APPROVED:
        raise PublishError(f"{episode} must be approved before publishing")
    published_at = published_at or timezone.now()
    episode.status = Episode.Status.PUBLISHED
    episode.youtube_video_id = youtube_video_id
    episode.published_at = published_at
    episode.voting_closes_at = published_at + timedelta(hours=settings.VOTING_WINDOW_HOURS)
    episode.save()

    series = episode.series
    if series.status in (Series.Status.PILOT, Series.Status.ACTIVE):
        lifecycle.transition(series, Series.Status.VOTING)
    return episode
