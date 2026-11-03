"""
Tests for sprint migrations (loading from sprints.csv, idempotency, fresh database).
"""

import datetime
import importlib
from django.apps import apps
from django.test import TestCase

from sprints.models import Sprint
from projects.models import Project

# Dynamically import migration module with numeric name prefix
migration_0002 = importlib.import_module("sprints.migrations.0002_load_sprints")
load_sprints_forward = migration_0002.load_sprints_forward
load_sprints_backward = migration_0002.load_sprints_backward


class SprintMigrationTests(TestCase):
    """Test data migration 0002_load_sprints idempotency and fresh database run."""

    @classmethod
    def setUpTestData(cls):
        # Ensure projects PRJ-001 through PRJ-008 exist so foreign keys resolve
        for i in range(1, 9):
            pid = f"PRJ-{i:03d}"
            Project.objects.get_or_create(
                project_id=pid,
                defaults={
                    "project_name": f"Project {i}",
                    "description": f"Test Project {i}",
                    "created_date": datetime.date(2025, 1, 1),
                    "lifecycle_status": "ACTIVE",
                },
            )

    def test_load_sprints_forward_idempotent(self):
        # Clear existing sprints
        Sprint.objects.all().delete()
        self.assertEqual(Sprint.objects.count(), 0)

        # Run forward first time
        load_sprints_forward(apps, None)
        count_first = Sprint.objects.count()
        self.assertEqual(count_first, 48)

        # Run forward second time (idempotency check)
        load_sprints_forward(apps, None)
        count_second = Sprint.objects.count()
        self.assertEqual(count_second, 48)

        # Verify all statuses are uppercase COMPLETED
        self.assertEqual(
            Sprint.objects.filter(status="COMPLETED").count(),
            48,
        )

        # Verify reverse migration cleans up safely
        load_sprints_backward(apps, None)
        self.assertEqual(Sprint.objects.count(), 0)
