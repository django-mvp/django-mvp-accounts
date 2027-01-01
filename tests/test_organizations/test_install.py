"""What it takes to turn organisations on: the app, the routes and a project without them.

The subject is the test project's wiring, so the module mirrors no single source
file beside ``mvp_accounts/organizations/__init__.py``.
"""

from io import StringIO

from django.apps import apps
from django.core.management import call_command

from demo import urls as demo_urls
from tests import urls_without_organizations


class TestOrganizationsInstalled:
    def test_the_app_is_loaded(self) -> None:
        assert apps.is_installed("organizations")

    def test_no_migration_is_missing(self, db) -> None:
        output = StringIO()

        call_command(
            "makemigrations",
            "organizations",
            check=True,
            dry_run=True,
            stdout=output,
        )

        assert "No changes detected" in output.getvalue()


class TestOrganizationRoutes:
    def test_the_demo_includes_the_organisation_routes_when_the_app_is_installed(
        self,
    ) -> None:
        assert demo_urls.organization_urlpatterns
        assert all(
            pattern in demo_urls.urlpatterns
            for pattern in demo_urls.organization_urlpatterns
        )

    def test_a_project_without_the_app_has_none_of_them(self) -> None:
        without = urls_without_organizations.urlpatterns

        assert not any(
            pattern in without for pattern in demo_urls.organization_urlpatterns
        )
        assert len(without) == len(demo_urls.urlpatterns) - len(
            demo_urls.organization_urlpatterns
        )
