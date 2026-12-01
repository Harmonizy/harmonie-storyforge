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
    # Analytics and comment votes from Windsor.ai every 30 minutes.
    "collect-feedback": {"task": "stories.tasks.collect_feedback", "schedule": crontab(minute="5,35")},
    # 06:00 Bangkok: daily autopilot (showrunner -> director -> quality gate -> render/upload).
    "daily-autopilot": {"task": "stories.tasks.run_autopilot", "schedule": crontab(hour=6, minute=0)},
}
