# Generated manually for specification compliance
from __future__ import annotations

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("email", models.EmailField(blank=True, max_length=254, null=True, unique=True)),
                (
                    "google_sub",
                    models.CharField(blank=True, max_length=255, null=True, unique=True),
                ),
                (
                    "device_key",
                    models.UUIDField(blank=True, null=True, unique=True),
                ),
                ("reminder_opt_in", models.BooleanField(default=False)),
                ("include_sensitive_in_emails", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="TodoList",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("device_key", models.UUIDField(blank=True, null=True)),
                ("name", models.CharField(max_length=120)),
                (
                    "kind",
                    models.CharField(
                        choices=[
                            ("normal", "Normal"),
                            ("prioritized", "Prioritized"),
                            ("sensitive", "Sensitive"),
                        ],
                        default="normal",
                        max_length=20,
                    ),
                ),
                ("color", models.CharField(default="#4F46E5", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="lists",
                        to="todos.userprofile",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="Task",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("title", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True, null=True)),
                ("order_index", models.PositiveIntegerField(default=0)),
                ("is_completed", models.BooleanField(default=False)),
                ("activated_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("is_sensitive", models.BooleanField(default=False)),
                (
                    "priority",
                    models.CharField(
                        choices=[
                            ("none", "None"),
                            ("low", "Low"),
                            ("medium", "Medium"),
                            ("high", "High"),
                        ],
                        default="none",
                        max_length=10,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "list",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tasks",
                        to="todos.todolist",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="ReminderLog",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("device_key", models.UUIDField(blank=True, null=True)),
                ("task_ids", models.JSONField(default=list)),
                ("sent_at", models.DateTimeField(auto_now_add=True)),
                ("email", models.EmailField(max_length=254)),
                ("window_start", models.DateTimeField()),
                ("window_end", models.DateTimeField()),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to="todos.userprofile",
                    ),
                ),
            ],
        ),
        migrations.AddConstraint(
            model_name="todolist",
            constraint=models.CheckConstraint(
                check=models.Q(("owner__isnull", False)) | models.Q(("device_key__isnull", False)),
                name="todo_list_owner_or_device_key",
            ),
        ),
        migrations.AddConstraint(
            model_name="task",
            constraint=models.UniqueConstraint(
                fields=["list", "order_index"], name="task_unique_order_per_list"
            ),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["email"], name="userprofile_email_idx"),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["google_sub"], name="userprofile_google_idx"),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["device_key"], name="userprofile_device_idx"),
        ),
        migrations.AddIndex(
            model_name="todolist",
            index=models.Index(fields=["owner", "created_at"], name="list_owner_created_idx"),
        ),
        migrations.AddIndex(
            model_name="todolist",
            index=models.Index(fields=["device_key", "created_at"], name="list_device_created_idx"),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(fields=["list", "order_index"], name="task_list_order_idx"),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(
                fields=["is_completed", "activated_at"], name="task_completed_activated_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(
                fields=["is_sensitive", "is_completed"], name="task_sensitive_completed_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="reminderlog",
            index=models.Index(fields=["email"], name="reminder_email_idx"),
        ),
        migrations.AddIndex(
            model_name="reminderlog",
            index=models.Index(fields=["sent_at"], name="reminder_sent_idx"),
        ),
    ]
