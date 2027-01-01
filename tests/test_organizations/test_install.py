"""What it takes to turn organisations on: the app and the routes.

The subject is the test project's wiring, so the module mirrors no source file.
"""

import textwrap
import tomllib
from io import StringIO
from pathlib import Path

import pytest
from django.apps import apps
from django.core.management import call_command
from packaging.requirements import Requirement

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


IMPORT_SCRIPT = textwrap.dedent(
    """
    import json
    import sys

    import mvp_accounts.organizations.access
    import mvp_accounts.organizations.current

    print(json.dumps({
        "imported": sorted(
            name for name in sys.modules if name.split(".")[0] == "organizations"
        ),
    }))
    """
)

PYPROJECT = Path(__file__).parents[2] / "pyproject.toml"


@pytest.mark.slow
class TestImportingWithoutDjangoOrganizations:
    def test_the_access_and_current_modules_do_not_import_it(
        self, run_in_subprocess
    ) -> None:
        result = run_in_subprocess("tests.settings", IMPORT_SCRIPT)

        assert result["imported"] == []


class TestTheExtra:
    def test_it_is_bounded_to_one_major_version(self) -> None:
        extras = tomllib.loads(PYPROJECT.read_text())["project"][
            "optional-dependencies"
        ]
        requirement = Requirement(extras["organizations"][0])
        bounds = {spec.operator: spec.version for spec in requirement.specifier}
        lower, upper = bounds[">="].split("."), bounds["<"].split(".")

        assert requirement.name == "django-organizations"
        assert upper == [str(int(lower[0]) + 1)]
