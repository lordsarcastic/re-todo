from __future__ import annotations

from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from app.todos import views as todo_views

router = DefaultRouter()
router.register(r"lists", todo_views.TodoListViewSet, basename="list")
router.register(r"tasks", todo_views.TaskViewSet, basename="task")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path(
        "api/lists/<uuid:list_id>/tasks",
        todo_views.ListTasksView.as_view(),
        name="list-tasks",
    ),
    path(
        "api/lists/<uuid:list_id>/tasks/reorder",
        todo_views.ReorderTasksView.as_view(),
        name="task-reorder",
    ),
    path(
        "api/tasks/<uuid:pk>/complete", todo_views.CompleteTaskView.as_view(), name="task-complete"
    ),
    path("api/tasks/<uuid:pk>/readd", todo_views.ReaddTaskView.as_view(), name="task-readd"),
    path("api/me/settings", todo_views.SettingsView.as_view(), name="settings"),
    path("api/health", todo_views.HealthView.as_view(), name="health"),
]
