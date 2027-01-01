"""What installing the ``mcp`` extra gives the suite: django-mcpz's apps and routes.

The subject is the project's settings and urlconf rather than a Python module,
so the module mirrors no source file.
"""

from django.apps import apps
from django.core.management import call_command
from django.urls import reverse


class TestMcpInstall:
    def test_the_django_mcpz_apps_are_loaded(self) -> None:
        assert apps.is_installed("django_mcpz")
        assert apps.is_installed("django_mcpz.oauth")

    def test_the_oauth_routes_are_included(self) -> None:
        assert reverse("django_mcpz_oauth:authorize")

    def test_the_apps_leave_no_migration_to_make(self, db) -> None:
        call_command("makemigrations", check=True, dry_run=True, verbosity=0)
