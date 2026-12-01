from django.core.management.base import BaseCommand

from stories.services import autopilot


class Command(BaseCommand):
    help = "Run the daily autopilot once (same as the 06:00 Celery task)."

    def handle(self, *args, **options):
        run = autopilot.run()
        self.stdout.write(run.summary)
