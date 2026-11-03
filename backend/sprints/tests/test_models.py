"""
Tests for Sprint model validation and server-side ID generation.
"""

from datetime import date
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from sprints.models import Sprint
from sprints.services import generate_sprint_id
from .test_helpers import SprintTestCase


class SprintModelTests(SprintTestCase):
    """Test model validation rules and ID generation."""

    def test_valid_sprint_creation(self):
        sprint = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            goal="Ship MVP",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
            status=Sprint.Status.PLANNED,
            created_by=self.pm1,
        )
        self.assertEqual(sprint.sprint_id, "SP-01-01")
        self.assertEqual(str(sprint), "SP-01-01 – Sprint 1 (PRJ-001)")

    def test_end_date_before_start_date_raises_validation_error(self):
        sprint = Sprint(
            sprint_id="SP-01-02",
            project=self.project1,
            sprint_name="Sprint 2",
            start_date=date(2025, 2, 14),
            end_date=date(2025, 2, 1),  # before start
            status=Sprint.Status.PLANNED,
        )
        with self.assertRaises(ValidationError):
            sprint.full_clean()

    def test_sprint_name_unique_per_project(self):
        Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
        )
        with self.assertRaises(IntegrityError):
            Sprint.objects.create(
                sprint_id="SP-01-02",
                project=self.project1,
                sprint_name="Sprint 1",  # duplicate name for same project
                start_date=date(2025, 2, 15),
                end_date=date(2025, 2, 28),
            )

    def test_same_sprint_name_allowed_in_different_projects(self):
        s1 = Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
        )
        s2 = Sprint.objects.create(
            sprint_id="SP-02-01",
            project=self.project2,
            sprint_name="Sprint 1",  # same name, different project
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
        )
        self.assertEqual(s1.sprint_name, s2.sprint_name)
        self.assertNotEqual(s1.project_id, s2.project_id)

    def test_id_generation_empty_project(self):
        # Project PRJ-001 with no sprints yet
        new_id = generate_sprint_id(self.project1.project_id)
        self.assertEqual(new_id, "SP-01-01")

    def test_id_generation_sequence_increment(self):
        # Create SP-01-01 and SP-01-02
        Sprint.objects.create(
            sprint_id="SP-01-01",
            project=self.project1,
            sprint_name="Sprint 1",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 2, 14),
        )
        Sprint.objects.create(
            sprint_id="SP-01-06",
            project=self.project1,
            sprint_name="Sprint 6",
            start_date=date(2025, 3, 1),
            end_date=date(2025, 3, 14),
        )
        next_id = generate_sprint_id("PRJ-001")
        self.assertEqual(next_id, "SP-01-07")

    def test_id_generation_for_project_three(self):
        # PRJ-003 with highest sequence 6 gives SP-03-07
        Sprint.objects.create(
            sprint_id="SP-03-06",
            project=self.project1,
            sprint_name="Sprint 6",
            start_date=date(2025, 3, 1),
            end_date=date(2025, 3, 14),
        )
        next_id = generate_sprint_id("PRJ-003")
        self.assertEqual(next_id, "SP-03-07")

