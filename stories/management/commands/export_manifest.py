import json

from django.core.management.base import BaseCommand

from stories.models import Episode
from stories.services.render import build_manifest


class Command(BaseCommand):
    help = "Print the Remotion render manifest (JSON) for an episode."

    def add_arguments(self, parser):
        parser.add_argument("episode_id", type=int)

    def handle(self, *args, episode_id, **options):
        ep = Episode.objects.get(pk=episode_id)
        self.stdout.write(json.dumps(build_manifest(ep), ensure_ascii=False, indent=2))
