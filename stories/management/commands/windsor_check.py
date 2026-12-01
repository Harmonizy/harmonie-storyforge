from django.core.management.base import BaseCommand

from stories.services import windsor


class Command(BaseCommand):
    help = "Check the Windsor.ai connection: prints the last 7 days of YouTube views per video."

    def handle(self, *args, **options):
        try:
            rows = windsor.query("youtube", ["video", "views"], date_preset="last_7d")
        except windsor.WindsorError as e:
            self.stderr.write(self.style.ERROR(str(e)))
            return
        totals = {}
        for r in rows:
            totals[r.get("video")] = totals.get(r.get("video"), 0) + int(float(r.get("views") or 0))
        self.stdout.write(self.style.SUCCESS(f"Connected. {len(totals)} video(s) in the last 7 days."))
        for vid, views in sorted(totals.items(), key=lambda x: -x[1])[:20]:
            self.stdout.write(f"  {vid}: {views} views")
