from django.conf import settings
from django.core.management.base import BaseCommand

from stories.services.youtube import SCOPES


class Command(BaseCommand):
    help = "Authorize the YouTube channel once and save the OAuth token."

    def add_arguments(self, parser):
        parser.add_argument("--client-secret", required=True, help="Path to the OAuth client JSON")

    def handle(self, *args, client_secret, **options):
        from google_auth_oauthlib.flow import InstalledAppFlow

        flow = InstalledAppFlow.from_client_secrets_file(client_secret, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(settings.YOUTUBE_TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        self.stdout.write(self.style.SUCCESS(f"Saved token to {settings.YOUTUBE_TOKEN_FILE}"))
