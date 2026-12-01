from django.core.management.base import BaseCommand

from stories.services import automation


class Command(BaseCommand):
    help = "Close finished voting windows, update series status and revive requested series."

    def handle(self, *args, **options):
        for line in automation.close_due_votes() + automation.revive_requested():
            self.stdout.write(line)
