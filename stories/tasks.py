from celery import shared_task

from stories.services import automation


@shared_task
def close_due_votes():
    return automation.close_due_votes() + automation.revive_requested()


@shared_task
def produce_episodes():
    return automation.produce_episodes()
