from __future__ import annotations

import uuid

from django.db import models
from django.db.models import Q


class UserProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, null=True, blank=True)
    google_sub = models.CharField(max_length=255, unique=True, null=True, blank=True)
    device_key = models.UUIDField(unique=True, null=True, blank=True)
    reminder_opt_in = models.BooleanField(default=False)
    include_sensitive_in_emails = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["email"], name="userprofile_email_idx"),
            models.Index(fields=["google_sub"], name="userprofile_google_idx"),
            models.Index(fields=["device_key"], name="userprofile_device_idx"),
        ]

    def __str__(self) -> str:
        return self.email or str(self.device_key)


class TodoList(models.Model):
    KIND_NORMAL = "normal"
    KIND_PRIORITIZED = "prioritized"
    KIND_SENSITIVE = "sensitive"
    KIND_CHOICES = [
        (KIND_NORMAL, "Normal"),
        (KIND_PRIORITIZED, "Prioritized"),
        (KIND_SENSITIVE, "Sensitive"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        UserProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lists",
    )
    device_key = models.UUIDField(null=True, blank=True)
    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=KIND_NORMAL)
    color = models.CharField(max_length=20, default="#4F46E5")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=Q(owner__isnull=False) | Q(device_key__isnull=False),
                name="todo_list_owner_or_device_key",
            )
        ]
        indexes = [
            models.Index(fields=["owner", "created_at"], name="list_owner_created_idx"),
            models.Index(fields=["device_key", "created_at"], name="list_device_created_idx"),
        ]

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    PRIORITY_NONE = "none"
    PRIORITY_LOW = "low"
    PRIORITY_MEDIUM = "medium"
    PRIORITY_HIGH = "high"
    PRIORITY_CHOICES = [
        (PRIORITY_NONE, "None"),
        (PRIORITY_LOW, "Low"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_HIGH, "High"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    list = models.ForeignKey(TodoList, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(default=0)
    is_completed = models.BooleanField(default=False)
    activated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_sensitive = models.BooleanField(default=False)
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_NONE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order_index", "created_at"]
        indexes = [
            models.Index(fields=["list", "order_index"], name="task_list_order_idx"),
            models.Index(
                fields=["is_completed", "activated_at"], name="task_completed_activated_idx"
            ),
            models.Index(
                fields=["is_sensitive", "is_completed"], name="task_sensitive_completed_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["list", "order_index"],
                name="task_unique_order_per_list",
            )
        ]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if self.list_id and self.list.kind == TodoList.KIND_SENSITIVE:
            self.is_sensitive = True
        if self.priority == self.PRIORITY_NONE and self.list.kind == TodoList.KIND_PRIORITIZED:
            self.priority = self.PRIORITY_HIGH
        super().save(*args, **kwargs)

    def move_to_order_end(self) -> None:
        last_index = self.list.tasks.aggregate(models.Max("order_index"))["order_index__max"] or 0
        self.order_index = last_index + 1


class ReminderLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(UserProfile, null=True, blank=True, on_delete=models.SET_NULL)
    device_key = models.UUIDField(null=True, blank=True)
    task_ids = models.JSONField(default=list)
    sent_at = models.DateTimeField(auto_now_add=True)
    email = models.EmailField()
    window_start = models.DateTimeField()
    window_end = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["email"], name="reminder_email_idx"),
            models.Index(fields=["sent_at"], name="reminder_sent_idx"),
        ]

    def __str__(self) -> str:
        return f"Reminder {self.email} at {self.sent_at:%Y-%m-%d %H:%M}"
