from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from app.todos.models import Task, TodoList, UserProfile

pytestmark = pytest.mark.django_db


def auth_client(device_key: uuid.UUID) -> APIClient:
    client = APIClient()
    client.defaults["HTTP_X_DEVICE_KEY"] = str(device_key)
    return client


def test_todo_list_creation_binds_device_key():
    device_key = uuid.uuid4()
    client = auth_client(device_key)

    response = client.post(
        reverse("list-list"),
        {"name": "Inbox", "kind": TodoList.KIND_NORMAL, "color": "#4F46E5"},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    todo_list = TodoList.objects.get(id=response.data["id"])
    assert todo_list.device_key == device_key


def test_list_creation_without_device_key_fails():
    client = APIClient()

    response = client.post(
        reverse("list-list"),
        {"name": "Inbox", "kind": TodoList.KIND_NORMAL, "color": "#4F46E5"},
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_list_tasks_filters_completed_flag():
    device_key = uuid.uuid4()
    todo_list = TodoList.objects.create(name="Inbox", device_key=device_key)
    Task.objects.create(list=todo_list, title="Do now", is_completed=False, order_index=1)
    Task.objects.create(list=todo_list, title="Done", is_completed=True, order_index=2)
    client = auth_client(device_key)

    url = reverse("list-tasks", kwargs={"list_id": todo_list.id})
    response = client.get(url + "?completed=false")

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]["title"] == "Do now"


def test_complete_task_endpoint_marks_completed(monkeypatch):
    device_key = uuid.uuid4()
    todo_list = TodoList.objects.create(name="Inbox", device_key=device_key)
    task = Task.objects.create(list=todo_list, title="Finish", order_index=1)
    client = auth_client(device_key)
    captured: list[str] = []

    def fake_enqueue(task_id: str):
        captured.append(task_id)

    monkeypatch.setattr("app.todos.views.todo_tasks.enqueue_readd_task", fake_enqueue)

    response = client.patch(
        reverse("task-complete", kwargs={"pk": task.id}),
        {"completed": True},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    task.refresh_from_db()
    assert task.is_completed is True
    assert task.completed_at is not None
    assert [str(task_id) for task_id in captured] == [str(task.id)]


def test_settings_view_creates_profile_for_device():
    device_key = uuid.uuid4()
    client = auth_client(device_key)

    response = client.patch(
        reverse("settings"),
        {"email": "user@example.com", "reminder_opt_in": True},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    profile = UserProfile.objects.get(device_key=device_key)
    assert profile.email == "user@example.com"
    assert profile.reminder_opt_in is True


def test_health_endpoint_uses_config(monkeypatch):
    client = APIClient()
    fake_settings = SimpleNamespace(app_version="1.2.3", app_commit="deadbeef")
    monkeypatch.setattr("app.todos.views.get_settings", lambda: fake_settings)

    response = client.get(reverse("health"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["version"] == "1.2.3"
    assert response.data["commit"] == "deadbeef"
