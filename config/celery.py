import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("storyforge")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    # Check voting windows every 15 minutes.
    "close-due-votes": {"task": "stories.tasks.close_due_votes", "schedule": crontab(minute="*/15")},
    # 06:00 Bangkok: morning production run (drafts wait for human approval).
    "morning-production": {"task": "stories.tasks.produce_episodes", "schedule": crontab(hour=6, minute=0)},
}
