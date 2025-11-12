from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import ReminderLog, Task, UserProfile
from .services import readd_task


@shared_task(name="app.todos.tasks.readd_task")
def readd_task_job(task_id: str) -> None:
    try:
        task = Task.objects.select_related("list").get(id=task_id)
    except Task.DoesNotExist:
        return
    readd_task(task)


def enqueue_readd_task(task_id: str) -> None:
    countdown = max(settings.READD_GRACE_SECONDS, 0)
    readd_task_job.apply_async(args=[str(task_id)], countdown=countdown)


@shared_task(name="app.todos.tasks.send_three_hour_reminders")
def send_three_hour_reminders() -> None:
    threshold = timezone.now() - timedelta(hours=settings.REMINDER_LOOKBACK_HOURS)
    window_end = timezone.now()
    profiles = UserProfile.objects.filter(reminder_opt_in=True, email__isnull=False)
    for profile in profiles:
        tasks_qs = Task.objects.filter(
            list__owner=profile,
            is_completed=False,
            activated_at__lte=threshold,
        )
        if not profile.include_sensitive_in_emails:
            tasks_qs = tasks_qs.filter(is_sensitive=False)
        task_ids = list(tasks_qs.values_list("id", flat=True))
        if not task_ids:
            continue
        ReminderLog.objects.create(
            user=profile,
            device_key=profile.device_key,
            task_ids=task_ids,
            email=profile.email,
            window_start=threshold,
            window_end=window_end,
        )
