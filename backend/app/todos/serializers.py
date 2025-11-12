from __future__ import annotations

import uuid

from django.utils import timezone
from rest_framework import serializers

from .models import ReminderLog, Task, TodoList, UserProfile


class TodoListSerializer(serializers.ModelSerializer):
    class Meta:
        model = TodoList
        fields = [
            "id",
            "name",
            "kind",
            "color",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class TaskSerializer(serializers.ModelSerializer):
    list_id = serializers.UUIDField(source="list.id", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "list_id",
            "title",
            "description",
            "order_index",
            "is_completed",
            "activated_at",
            "completed_at",
            "is_sensitive",
            "priority",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "list_id",
            "order_index",
            "is_completed",
            "activated_at",
            "completed_at",
            "is_sensitive",
            "created_at",
            "updated_at",
        ]


class TaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["title", "description", "priority"]


class TaskUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["title", "description", "priority"]
        extra_kwargs = {field: {"required": False} for field in fields}


class CompleteTaskSerializer(serializers.Serializer):
    completed = serializers.BooleanField()


class ReorderSerializer(serializers.Serializer):
    orderedIds = serializers.ListField(child=serializers.UUIDField())

    def validate_orderedIds(self, value):
        if not value:
            raise serializers.ValidationError("orderedIds cannot be empty")
        return value


class SettingsSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_null=True)

    class Meta:
        model = UserProfile
        fields = ["email", "reminder_opt_in", "include_sensitive_in_emails"]


class ReminderLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReminderLog
        fields = "__all__"


class DeviceKeySerializer(serializers.Serializer):
    device_key = serializers.UUIDField(default=uuid.uuid4)


class HealthSerializer(serializers.Serializer):
    ok = serializers.BooleanField(default=True)
    version = serializers.CharField()
    commit = serializers.CharField()
