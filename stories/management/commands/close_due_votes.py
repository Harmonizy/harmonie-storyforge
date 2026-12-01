from django.core.management.base import BaseCommand
from django.utils import timezone

from stories.models import Episode, Series
from stories.services import lifecycle, voting


class Command(BaseCommand):
    help = "Close voting on episodes whose voting window ended and update series status."

    def handle(self, *args, **options):
        due = Episode.objects.filter(
            status=Episode.Status.PUBLISHED, voting_closes_at__lte=timezone.now()
        ).select_related("series")
        for ep in due:
            decision = voting.close_voting(ep)
            series = ep.series
            if series.status == Series.Status.VOTING:
                new_status = lifecycle.evaluate_after_voting(
                    series, views=ep.views, votes=decision.total, has_winner=decision.winner is not None
                )
            else:
                new_status = series.status
            winner = f"{decision.winner.label}. {decision.winner.text}" if decision.winner else "no decision"
            self.stdout.write(f"{ep}: {decision.total} votes, {winner} -> series {new_status}")
