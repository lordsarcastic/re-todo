from __future__ import annotations

import uuid

import pytest

from app.todos.models import Task, TodoList

pytestmark = pytest.mark.django_db


def test_sensitive_list_forces_tasks_to_be_sensitive():
    todo_list = TodoList.objects.create(
        name="Secrets",
        kind=TodoList.KIND_SENSITIVE,
        device_key=uuid.uuid4(),
    )

    task = Task.objects.create(list=todo_list, title="Hidden")

    assert task.is_sensitive is True


def test_prioritized_list_sets_default_high_priority():
    todo_list = TodoList.objects.create(
        name="Priorities",
        kind=TodoList.KIND_PRIORITIZED,
        device_key=uuid.uuid4(),
    )

    task = Task.objects.create(list=todo_list, title="Important")

    assert task.priority == Task.PRIORITY_HIGH


def test_move_to_order_end_updates_order_index():
    todo_list = TodoList.objects.create(name="General", device_key=uuid.uuid4())
    first = Task.objects.create(list=todo_list, title="First", order_index=1)
    Task.objects.create(list=todo_list, title="Last", order_index=5)

    first.move_to_order_end()

    assert first.order_index == 6
