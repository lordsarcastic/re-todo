from __future__ import annotations

from django.db import models, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, mixins, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from app.config import get_settings

from . import services
from . import tasks as todo_tasks
from .models import Task, UserProfile
from .serializers import (
    CompleteTaskSerializer,
    HealthSerializer,
    ReorderSerializer,
    SettingsSerializer,
    TaskCreateSerializer,
    TaskSerializer,
    TaskUpdateSerializer,
    TodoListSerializer,
)


class ActorMixin:
    _actor = None

    def get_actor(self):
        if self._actor is None:
            self._actor = services.resolve_actor(self.request)
        return self._actor


class TodoListViewSet(ActorMixin, viewsets.ModelViewSet):
    serializer_class = TodoListSerializer

    def get_queryset(self):
        return services.scoped_lists(self.get_actor()).order_by("created_at")

    def perform_create(self, serializer):
        actor = self.get_actor()
        if actor.profile:
            serializer.save(owner=actor.profile)
        else:
            serializer.save(device_key=services.require_device_key(actor))


class ListTasksView(ActorMixin, generics.ListCreateAPIView):
    queryset = Task.objects.select_related("list")
    created_task: Task | None = None

    def get_serializer_class(self) -> TaskCreateSerializer | TaskSerializer:
        if self.request.method == "POST":
            return TaskCreateSerializer
        return TaskSerializer

    def get_queryset(self):
        actor = self.get_actor()
        queryset = services.scoped_tasks(actor).filter(list_id=self.kwargs["list_id"])
        completed = self.request.query_params.get("completed")
        if completed == "true":
            queryset = queryset.filter(is_completed=True)
        elif completed == "false":
            queryset = queryset.filter(is_completed=False)
        return queryset.order_by("order_index")

    def perform_create(self, serializer):
        actor = self.get_actor()
        todo_list = get_object_or_404(services.scoped_lists(actor), pk=self.kwargs["list_id"])
        services.ensure_list_binding(todo_list, actor)
        max_index = todo_list.tasks.aggregate(models.Max("order_index"))["order_index__max"] or 0
        self.created_task = serializer.save(
            list=todo_list,
            order_index=max_index + 1,
            is_completed=False,
            activated_at=timezone.now(),
            is_sensitive=todo_list.kind == todo_list.KIND_SENSITIVE,
            priority=serializer.validated_data.get("priority")
            or (
                Task.PRIORITY_HIGH
                if todo_list.kind == todo_list.KIND_PRIORITIZED
                else Task.PRIORITY_NONE
            ),
        )

    def create(self, request, *args, **kwargs):
        self.created_task = None
        response = super().create(request, *args, **kwargs)
        if self.created_task:
            data = TaskSerializer(self.created_task).data
            self.created_task = None
            return Response(data, status=response.status_code)
        return response


class TaskViewSet(
    ActorMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Task.objects.select_related("list")

    def get_queryset(self):
        return services.scoped_tasks(self.get_actor())

    def get_serializer_class(self):
        if self.action == "partial_update":
            return TaskUpdateSerializer
        return TaskSerializer

    def perform_update(self, serializer):
        serializer.save(updated_at=timezone.now())


class CompleteTaskView(ActorMixin, APIView):
    def patch(self, request, pk: str):
        serializer = CompleteTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = get_object_or_404(services.scoped_tasks(self.get_actor()), pk=pk)
        if serializer.validated_data.get("completed"):
            services.complete_task(task)
            todo_tasks.enqueue_readd_task(task.id)
        return Response(TaskSerializer(task).data)


class ReaddTaskView(ActorMixin, APIView):
    def patch(self, request, pk: str):
        task = get_object_or_404(services.scoped_tasks(self.get_actor()), pk=pk)
        services.readd_task(task)
        return Response(TaskSerializer(task).data)


class ReorderTasksView(ActorMixin, APIView):
    def patch(self, request, list_id: str):
        serializer = ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = self.get_actor()
        todo_list = get_object_or_404(services.scoped_lists(actor), pk=list_id)
        ordered_ids = serializer.validated_data["orderedIds"]
        with transaction.atomic():
            now = timezone.now()
            for index, task_id in enumerate(ordered_ids):
                Task.objects.filter(list=todo_list, id=task_id).update(
                    order_index=index, updated_at=now
                )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SettingsView(ActorMixin, APIView):
    def patch(self, request):
        actor = self.get_actor()
        device_key = services.require_device_key(actor)
        profile, _ = UserProfile.objects.get_or_create(device_key=device_key)
        serializer = SettingsSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(SettingsSerializer(profile).data)


class HealthView(APIView):
    def get(self, request):
        env_settings = get_settings()
        payload = {
            "ok": True,
            "version": env_settings.app_version,
            "commit": env_settings.app_commit,
        }
        serializer = HealthSerializer(payload)
        return Response(serializer.data)
