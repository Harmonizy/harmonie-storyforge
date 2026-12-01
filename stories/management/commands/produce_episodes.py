from django.core.management.base import BaseCommand

from stories.services import automation


class Command(BaseCommand):
    help = "Ask the AI director to draft episodes for series that are ready."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None)

    def handle(self, *args, limit, **options):
        for line in automation.produce_episodes(limit=limit):
            self.stdout.write(line)
