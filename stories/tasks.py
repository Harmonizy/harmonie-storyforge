from celery import shared_task

from stories.services import automation, autopilot


@shared_task
def collect_feedback():
    return autopilot.collect_feedback()


@shared_task
def close_due_votes():
    return automation.close_due_votes() + automation.revive_requested()


@shared_task
def run_autopilot():
    return autopilot.run().summary
