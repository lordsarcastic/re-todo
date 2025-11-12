from __future__ import annotations

import uuid
from dataclasses import dataclass

from django.db import models
from django.utils import timezone
from rest_framework import exceptions

from .models import Task, TodoList, UserProfile


@dataclass
class Actor:
    profile: UserProfile | None
    device_key: uuid.UUID | None


def parse_device_key(raw: str | None) -> uuid.UUID | None:
    if not raw:
        return None
    try:
        return uuid.UUID(str(raw))
    except ValueError as exc:
        raise exceptions.ValidationError("Invalid X-Device-Key header") from exc


def resolve_actor(request) -> Actor:
    device_key = parse_device_key(request.headers.get("X-Device-Key"))
    profile = None
    if device_key:
        profile = UserProfile.objects.filter(device_key=device_key).first()
    return Actor(profile=profile, device_key=device_key)


def require_device_key(actor: Actor) -> uuid.UUID:
    if actor.device_key is None:
        raise exceptions.NotAuthenticated("X-Device-Key header required")
    return actor.device_key


def scoped_lists(actor: Actor):
    queryset = TodoList.objects.all()
    if actor.profile:
        return queryset.filter(owner=actor.profile)
    if actor.device_key:
        return queryset.filter(device_key=actor.device_key)
    return queryset.none()


def scoped_tasks(actor: Actor):
    queryset = Task.objects.select_related("list")
    if actor.profile:
        return queryset.filter(list__owner=actor.profile)
    if actor.device_key:
        return queryset.filter(list__device_key=actor.device_key)
    return queryset.none()


def ensure_list_binding(todo_list: TodoList, actor: Actor) -> None:
    if todo_list.owner_id:
        return
    if todo_list.device_key:
        return
    if actor.profile:
        todo_list.owner = actor.profile
        todo_list.save(update_fields=["owner"])
    elif actor.device_key:
        todo_list.device_key = actor.device_key
        todo_list.save(update_fields=["device_key"])
    else:
        raise exceptions.ValidationError("Unable to bind list without device key or owner")


def move_task_to_list_end(task: Task) -> Task:
    max_index = task.list.tasks.aggregate(models.Max("order_index"))["order_index__max"] or 0
    task.order_index = max_index + 1
    task.save(update_fields=["order_index", "updated_at"])
    return task


def complete_task(task: Task) -> Task:
    task.is_completed = True
    task.completed_at = timezone.now()
    task.save(update_fields=["is_completed", "completed_at", "updated_at"])
    return task


def readd_task(task: Task) -> Task:
    task.is_completed = False
    task.completed_at = None
    task.activated_at = timezone.now()
    max_index = task.list.tasks.aggregate(models.Max("order_index"))["order_index__max"] or 0
    task.order_index = max_index + 1
    task.save(
        update_fields=[
            "is_completed",
            "completed_at",
            "activated_at",
            "order_index",
            "updated_at",
        ]
    )
    return task
