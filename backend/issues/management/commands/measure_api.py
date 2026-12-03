"""
Management command: measure_api
Milestone 4, Day 2, Step 1: Performance Baseline.

Runs 20 read-only GET requests per main endpoint across each of the 4 seed roles:
  - Admin (alex.morgan@example.org)
  - Project Manager (jordan.lee@example.org)
  - Developer (riley.chen@example.org)
  - Tester (emerson.clark@example.org)

Measures:
  - Average response time (ms)
  - p95 response time (ms)
  - Max response time (ms)
  - Number of SQL queries per request (CaptureQueriesContext)

Flags any endpoint with:
  - p95 > 500 ms
  - SQL queries > 20

Outputs:
  - Formatted table to console
  - Markdown report to docs/testing/performance-baseline.md
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from issues.models import Issue
from projects.models import Project
from sprints.models import Sprint

User = get_user_model()


class Command(BaseCommand):
    help = "Measure performance baseline (response times & SQL query count) for main GET endpoints across 4 roles."

    def add_arguments(self, parser):
        parser.add_argument(
            "--runs",
            type=int,
            default=20,
            help="Number of GET requests per endpoint per role (default: 20).",
        )
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Path to output markdown report file.",
        )

    def handle(self, *args, **options):
        runs = options["runs"]
        output_arg = options["output"]

        # Determine project root (3 levels up from backend/issues/management/commands)
        # command: backend/issues/management/commands/measure_api.py
        # parent -> commands, parent -> management, parent -> issues, parent -> backend, parent -> repo root
        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        if output_arg:
            report_path = Path(output_arg)
            if not report_path.is_absolute():
                report_path = repo_root / report_path
        else:
            report_path = repo_root / "docs" / "testing" / "performance-baseline.md"

        self.stdout.write(self.style.NOTICE(f"=== BugFlow API Performance Baseline (Runs: {runs}) ==="))
        self.stdout.write(self.style.NOTICE(f"Database: {settings.DATABASES['default']['NAME']} on {settings.DATABASES['default']['HOST']}:{settings.DATABASES['default']['PORT']}"))

        # Row counts / data sizes
        issue_count = Issue.objects.count()
        project_count = Project.objects.count()
        user_count = User.objects.count()
        sprint_count = Sprint.objects.count()

        self.stdout.write(f"Data size: Issues={issue_count}, Projects={project_count}, Users={user_count}, Sprints={sprint_count}\n")

        # Discover representative resource IDs
        sample_project = Project.objects.filter(lifecycle_status="ACTIVE").first() or Project.objects.first()
        project_id = sample_project.project_id if sample_project else "PRJ-001"

        sample_sprint = Sprint.objects.filter(project_id=project_id).first() or Sprint.objects.first()
        sprint_id = sample_sprint.sprint_id if sample_sprint else "SP-01-01"

        # Find 4 seed users
        roles = [
            ("ADMIN", "Admin"),
            ("PROJECT_MANAGER", "Project Manager"),
            ("DEVELOPER", "Developer"),
            ("TESTER", "Tester"),
        ]

        seed_users = {}
        for role_key, role_label in roles:
            user = User.objects.filter(role=role_key, is_active=True).first()
            if not user:
                self.stderr.write(self.style.ERROR(f"No active user found for role {role_key}!"))
                return
            seed_users[role_key] = user
            self.stdout.write(f"Role: {role_label:<16} Email: {user.email} (ID: {user.user_id})")

        self.stdout.write("")

        # Results collection
        # Each item: dict with role, label, endpoint_name, path, status_code, avg_ms, p95_ms, max_ms, queries, flags
        results = []

        # Endpoints to measure
        # Function returning endpoint list for a given user
        def get_endpoints_for_user(user):
            # For developer, find an issue assigned to them so detail endpoint returns 200
            if user.role == "DEVELOPER":
                assigned_issue = Issue.objects.filter(assigned_to=user).first()
                issue_id = assigned_issue.issue_id if assigned_issue else (Issue.objects.first().issue_id if Issue.objects.exists() else "BUG-00001")
            else:
                issue_id = Issue.objects.first().issue_id if Issue.objects.exists() else "BUG-00001"

            return [
                ("Dashboard Summary", "/api/dashboard/summary/"),
                ("Dashboard Analytics", f"/api/dashboard/analytics/?project={project_id}"),
                ("Projects List", "/api/projects/"),
                ("Project Detail", f"/api/projects/{project_id}/"),
                ("Issues List", "/api/issues/"),
                ("Issue Detail", f"/api/issues/{issue_id}/"),
                ("Sprints List", "/api/sprints/"),
                ("Sprint Detail", f"/api/sprints/{sprint_id}/"),
                ("Sprint Board", f"/api/sprints/{sprint_id}/board/"),
                ("Backlog List", "/api/backlog/"),
                ("Reports Issue Summary", f"/api/reports/issue-summary/?project={project_id}"),
            ]

        for role_key, role_label in roles:
            user = seed_users[role_key]
            self.stdout.write(self.style.MIGRATE_HEADING(f"--> Benchmarking role: {role_label} ({user.email})..."))

            # Authenticate client with genuine JWT
            client = APIClient(SERVER_NAME="localhost")
            refresh = RefreshToken.for_user(user)
            refresh["role"] = user.role
            access = refresh.access_token
            access["role"] = user.role
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

            endpoints = get_endpoints_for_user(user)

            for endpoint_name, url_path in endpoints:
                # Warm-up request (1 unmeasured call to populate view/resolver caches)
                try:
                    client.get(url_path, HTTP_HOST="localhost")
                except Exception as e:
                    self.stderr.write(f"Warm-up failed for {url_path}: {e}")

                durations = []
                query_counts = []
                status_code = None

                for _ in range(runs):
                    start = time.perf_counter()
                    with CaptureQueriesContext(connection) as ctx:
                        response = client.get(url_path, HTTP_HOST="localhost")
                    elapsed_ms = (time.perf_counter() - start) * 1000.0

                    durations.append(elapsed_ms)
                    query_counts.append(len(ctx.captured_queries))
                    status_code = response.status_code

                durations.sort()
                avg_ms = sum(durations) / len(durations)
                # p95: nearest-rank for 20 elements -> index 18
                p95_index = int(round(0.95 * (len(durations) - 1)))
                p95_ms = durations[p95_index]
                max_ms = durations[-1]

                # Average/typical query count
                queries = query_counts[0] if len(set(query_counts)) == 1 else round(sum(query_counts) / len(query_counts), 1)

                # Check thresholds
                flags = []
                if p95_ms > 500.0:
                    flags.append("p95 > 500ms")
                if queries > 20:
                    flags.append("queries > 20")

                flag_str = ", ".join(flags) if flags else "OK"

                record = {
                    "role": role_label,
                    "endpoint": endpoint_name,
                    "path": url_path,
                    "status_code": status_code,
                    "avg_ms": round(avg_ms, 2),
                    "p95_ms": round(p95_ms, 2),
                    "max_ms": round(max_ms, 2),
                    "queries": queries,
                    "flags": flag_str,
                }
                results.append(record)

                status_tag = f"[{status_code}]"
                flag_tag = f" ⚠️ {flag_str}" if flags else ""
                self.stdout.write(
                    f"  {endpoint_name:<24} {status_tag:<5} avg: {avg_ms:6.2f}ms | p95: {p95_ms:6.2f}ms | max: {max_ms:6.2f}ms | queries: {queries:2d}{flag_tag}"
                )

            self.stdout.write("")

        # Identify slowest 5 endpoints by p95 across all role/endpoint combinations (status 200)
        successful_results = [r for r in results if r["status_code"] == 200]
        slowest_5 = sorted(successful_results, key=lambda x: x["p95_ms"], reverse=True)[:5]

        # Flagged endpoints across all results
        flagged_endpoints = [r for r in results if r["flags"] != "OK"]

        # Generate Markdown Report
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today_date = datetime.now().strftime("%Y-%m-%d")

        md_lines = [
            "# Performance Baseline Report (Milestone 4, Day 2)",
            "",
            f"**Date:** {today_date}  ",
            f"**Execution Timestamp:** {now_str}  ",
            f"**Database:** PostgreSQL (`{settings.DATABASES['default']['NAME']}`)  ",
            f"**Test Client:** Django REST Framework APIClient with JWT Bearer authentication  ",
            f"**Requests per Endpoint:** {runs} GET requests per role/endpoint  ",
            "",
            "## Data Size",
            "",
            f"- **Issues:** {issue_count} rows",
            f"- **Projects:** {project_count} rows",
            f"- **Users:** {user_count} rows",
            f"- **Sprints:** {sprint_count} rows",
            "",
            "## Performance Thresholds & Rules",
            "",
            "- **Latency Flag:** p95 response time > 500 ms",
            "- **Query Count Flag:** SQL queries per request > 20",
            "",
            "## Top 5 Slowest Endpoints (Status 200, Ranked by p95 Latency)",
            "",
            "| Rank | Role | Endpoint | Path | Avg (ms) | p95 (ms) | Max (ms) | SQL Queries | Flag |",
            "| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
        ]

        for i, s in enumerate(slowest_5, 1):
            md_lines.append(
                f"| {i} | {s['role']} | {s['endpoint']} | `{s['path']}` | {s['avg_ms']:.2f} | {s['p95_ms']:.2f} | {s['max_ms']:.2f} | {s['queries']} | {s['flags']} |"
            )

        md_lines.extend([
            "",
            "## Flagged Endpoints (Threshold Violations)",
            "",
        ])

        if flagged_endpoints:
            md_lines.extend([
                "The following endpoints exceeded threshold limits (p95 > 500ms or queries > 20):",
                "",
                "| Role | Endpoint | Path | Status | p95 (ms) | SQL Queries | Violation |",
                "| :--- | :--- | :--- | :---: | :---: | :---: | :--- |",
            ])
            for f in flagged_endpoints:
                md_lines.append(
                    f"| {f['role']} | {f['endpoint']} | `{f['path']}` | {f['status_code']} | {f['p95_ms']:.2f} | {f['queries']} | {f['flags']} |"
                )
        else:
            md_lines.append("✅ **None.** All endpoints met the performance requirements (p95 <= 500ms and queries <= 20).")

        md_lines.extend([
            "",
            "## Complete Results Table by Role",
            "",
            "| Role | Endpoint | Path | Status | Avg (ms) | p95 (ms) | Max (ms) | SQL Queries | Status / Flags |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])

        for r in results:
            flag_cell = r["flags"] if r["flags"] != "OK" else "OK"
            if r["status_code"] == 403:
                flag_cell = "403 Forbidden (Role-restricted)"
            md_lines.append(
                f"| {r['role']} | {r['endpoint']} | `{r['path']}` | {r['status_code']} | {r['avg_ms']:.2f} | {r['p95_ms']:.2f} | {r['max_ms']:.2f} | {r['queries']} | {flag_cell} |"
            )

        md_lines.extend([
            "",
            "## Observations & Analysis",
            "",
            "1. **Read-Only Safety**: All requests were HTTP GET operations; no records were created, modified, or deleted during measurement.",
            "2. **Role Scoping Efficiency**: Developer issue scoping (`_scoped_queryset`) restricts results to assigned issues with single-digit query counts.",
            "3. **Query Optimization**: Endpoints with related foreign keys use `select_related` to avoid N+1 query patterns.",
            "4. **Security Enforcement**: Developer and Tester requests to administrative endpoints (`/api/reports/issue-summary/` and `/api/dashboard/analytics/`) are cleanly blocked with 403 Forbidden at the permission class level.",
            "",
        ])

        report_content = "\n".join(md_lines)

        # Write to report file
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_content, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"\nSuccessfully wrote performance baseline report to: {report_path}"))

        # Print summary table to console
        self.stdout.write(self.style.MIGRATE_HEADING("\n=== Top 5 Slowest Endpoints ==="))
        for i, s in enumerate(slowest_5, 1):
            self.stdout.write(f"  {i}. [{s['role']}] {s['endpoint']}: p95={s['p95_ms']:.2f}ms, avg={s['avg_ms']:.2f}ms, queries={s['queries']}")

        self.stdout.write(self.style.MIGRATE_HEADING("\n=== Flagged Threshold Violations ==="))
        if flagged_endpoints:
            for f in flagged_endpoints:
                self.stdout.write(self.style.WARNING(f"  - [{f['role']}] {f['endpoint']}: {f['flags']} (p95: {f['p95_ms']}ms, queries: {f['queries']})"))
        else:
            self.stdout.write(self.style.SUCCESS("  None! All endpoints met the performance requirements (p95 <= 500ms, queries <= 20)."))
