from __future__ import annotations

import uuid

import pytest
from django.db import models
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.test import APIRequestFactory

from app.todos import services
from app.todos.models import Task, TodoList, UserProfile

pytestmark = pytest.mark.django_db


def test_parse_device_key_returns_uuid():
    device_key = uuid.uuid4()
    assert services.parse_device_key(str(device_key)) == device_key


def test_parse_device_key_none_returns_none():
    assert services.parse_device_key(None) is None


def test_parse_device_key_invalid_string_raises_validation_error():
    with pytest.raises(exceptions.ValidationError):
        services.parse_device_key("not-a-uuid")


def test_resolve_actor_with_known_profile():
    profile = UserProfile.objects.create(device_key=uuid.uuid4())
    request = APIRequestFactory().get("/", HTTP_X_DEVICE_KEY=str(profile.device_key))

    actor = services.resolve_actor(request)

    assert actor.profile == profile
    assert actor.device_key == profile.device_key


def test_resolve_actor_without_header_returns_anonymous_actor():
    request = APIRequestFactory().get("/")

    actor = services.resolve_actor(request)

    assert actor.profile is None
    assert actor.device_key is None


def test_require_device_key_missing_raises():
    actor = services.Actor(profile=None, device_key=None)
    with pytest.raises(exceptions.NotAuthenticated):
        services.require_device_key(actor)


def test_scoped_lists_returns_lists_for_profile():
    profile = UserProfile.objects.create(device_key=uuid.uuid4())
    other_profile = UserProfile.objects.create(device_key=uuid.uuid4())
    owned_list = TodoList.objects.create(name="Mine", owner=profile)
    TodoList.objects.create(name="Yours", owner=other_profile)
    actor = services.Actor(profile=profile, device_key=None)

    lists = list(services.scoped_lists(actor))

    assert lists == [owned_list]


def test_scoped_tasks_filters_by_device_key():
    device_key = uuid.uuid4()
    todo_list = TodoList.objects.create(name="Device", device_key=device_key)
    other_list = TodoList.objects.create(name="Other", device_key=uuid.uuid4())
    matching_task = Task.objects.create(list=todo_list, title="Match", order_index=1)
    Task.objects.create(list=other_list, title="Ignore", order_index=1)
    actor = services.Actor(profile=None, device_key=device_key)

    tasks = list(services.scoped_tasks(actor))

    assert tasks == [matching_task]


def test_move_task_to_list_end_appends_to_highest_order():
    todo_list = TodoList.objects.create(name="Backlog", device_key=uuid.uuid4())
    first = Task.objects.create(list=todo_list, title="First", order_index=1)
    Task.objects.create(list=todo_list, title="Last", order_index=5)

    updated = services.move_task_to_list_end(first)

    assert updated.order_index == 6
    first.refresh_from_db()
    assert first.order_index == 6


def test_complete_task_marks_task_and_sets_completed_timestamp():
    todo_list = TodoList.objects.create(name="Chores", device_key=uuid.uuid4())
    task = Task.objects.create(list=todo_list, title="Dishes")

    completed = services.complete_task(task)

    assert completed.is_completed is True
    assert completed.completed_at is not None


def test_readd_task_moves_task_back_into_active_queue():
    todo_list = TodoList.objects.create(name="Queue", device_key=uuid.uuid4())
    Task.objects.create(list=todo_list, title="Existing", order_index=5)
    task = Task.objects.create(
        list=todo_list,
        title="Finished",
        is_completed=True,
        completed_at=timezone.now(),
        order_index=1,
    )

    updated = services.readd_task(task)

    assert updated.is_completed is False
    assert updated.completed_at is None
    assert updated.activated_at is not None
    max_index = todo_list.tasks.aggregate(models.Max("order_index"))["order_index__max"]
    assert updated.order_index == max_index
