from __future__ import annotations

import uuid

import pytest
from django.db import models
from django.utils import timezone

from app.todos import services
from app.todos import tasks as todo_tasks
from app.todos.models import Task, TodoList

pytestmark = pytest.mark.django_db


def test_readd_task_job_resets_completion_state():
    todo_list = TodoList.objects.create(
        name="Inbox",
        kind=TodoList.KIND_NORMAL,
        device_key=uuid.uuid4(),
    )
    task = Task.objects.create(list=todo_list, title="Read notes", order_index=1)
    services.complete_task(task)
    assert task.is_completed is True

    before_readd = timezone.now()
    todo_tasks.readd_task_job(str(task.id))
    task.refresh_from_db()

    assert task.is_completed is False
    assert task.completed_at is None
    assert task.activated_at >= before_readd
    max_index = todo_list.tasks.aggregate(models.Max("order_index"))["order_index__max"]
    assert task.order_index == max_index
