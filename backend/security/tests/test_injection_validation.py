"""Milestone 4, Day 3: injection and input-validation tests (part A).

Uses only routes and helpers that already exist in the project. Stored-XSS and
field-level validation (part B) follow once the create payloads are confirmed.
"""
import json
import time

from django.db import connection
from django.urls import reverse
from rest_framework.test import APITestCase

from security.tests.test_jwt import STRONG_PASSWORD, make_user

INJECTIONS = [
    "' OR 1=1 --",
    "'; DROP TABLE issues_issue; --",
    "1; SELECT pg_sleep(5)",
    '" OR ""="',
    "1 UNION SELECT NULL --",
]
PARAMS = [
    "search", "q", "status", "priority", "project", "assignee", "assigned_to",
    "type", "severity", "sprint", "ordering", "sort",
]
LIST_ROUTES = ["issue-list-create", "sprint-list", "project-list-create", "backlog-list"]
ROLES = [
    ("ADMIN", "admin@example.org"),
    ("PROJECT_MANAGER", "pm@example.org"),
    ("DEVELOPER", "dev@example.org"),
    ("TESTER", "tester@example.org"),
]


def _count(data):
    if isinstance(data, dict):
        if "count" in data:
            return data["count"]
        if "results" in data:
            return len(data["results"])
        return None
    if isinstance(data, list):
        return len(data)
    return None


class InjectionValidationTests(APITestCase):
    def login(self, role, email):
        make_user(email, role)
        r = self.client.post(
            reverse("login"),
            {"email": email, "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def test_sql_injection_in_list_parameters(self):
        for role, email in ROLES:
            self.login(role, email)
            for route in LIST_ROUTES:
                base = self.client.get(reverse(route))
                base_count = _count(base.data) if base.status_code == 200 else None
                for param in PARAMS:
                    for payload in INJECTIONS:
                        with self.subTest(role=role, route=route, param=param, payload=payload):
                            started = time.monotonic()
                            r = self.client.get(reverse(route), {param: payload})
                            self.assertLess(r.status_code, 500)
                            self.assertLess(time.monotonic() - started, 4.0)
                            if r.status_code == 200 and base_count is not None:
                                n = _count(r.data)
                                if n is not None:
                                    self.assertLessEqual(n, base_count)
        self.assertIn("issues_issue", connection.introspection.table_names())

    def test_unauthenticated_requests_get_401(self):
        for route in LIST_ROUTES:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(route)).status_code, 401)

    def test_odd_identifiers_never_crash(self):
        self.login("ADMIN", "admin@example.org")
        odd = ["' OR 1=1 --", "A" * 3000, "%00", "<script>alert(1)</script>"]
        routes = [
            ("issue-detail", "issue_id"),
            ("sprint-detail", "sprint_id"),
            ("project-detail", "project_id"),
        ]
        for value in odd:
            for route, key in routes:
                with self.subTest(route=route, value=value[:20]):
                    r = self.client.get(reverse(route, kwargs={key: value}))
                    self.assertIn(r.status_code, (400, 404))

    def test_create_endpoints_reject_bad_bodies(self):
        self.login("ADMIN", "admin@example.org")
        for route in ["issue-list-create", "sprint-list", "project-list-create"]:
            url = reverse(route)
            with self.subTest(route=route, case="empty body"):
                self.assertEqual(self.client.post(url, {}, format="json").status_code, 400)
            with self.subTest(route=route, case="malformed json"):
                r = self.client.post(url, data='{"title": ', content_type="application/json")
                self.assertEqual(r.status_code, 400)
            with self.subTest(route=route, case="wrong types"):
                bad = {"title": ["a"], "project": {"x": 1}, "sprint_name": 123, "project_name": ["z"]}
                self.assertEqual(self.client.post(url, bad, format="json").status_code, 400)
            with self.subTest(route=route, case="very large body"):
                r = self.client.post(
                    url, json.dumps({"title": "x" * 3_000_000}), content_type="application/json"
                )
                self.assertIn(r.status_code, (400, 413))

    def test_invalid_pagination_never_crashes(self):
        self.login("ADMIN", "admin@example.org")
        for value in ["abc", "-1", "0", "99999999999999999999", "1e9"]:
            for route in LIST_ROUTES:
                for key in ("page", "page_size"):
                    with self.subTest(route=route, key=key, value=value):
                        r = self.client.get(reverse(route), {key: value})
                        self.assertLess(r.status_code, 500)

    def test_list_responses_are_json(self):
        self.login("ADMIN", "admin@example.org")
        for route in LIST_ROUTES:
            with self.subTest(route=route):
                r = self.client.get(reverse(route))
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r["Content-Type"].startswith("application/json"))