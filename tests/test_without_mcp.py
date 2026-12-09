"""What this package does without django-mcpz, and beside it without the app.

The first runs in a subprocess under ``tests/settings_without_mcp.py``: whether a
package can be imported is decided when Django starts, so the running suite,
which has django-mcpz, cannot show its absence. It is made unimportable before
Django starts, which is what an uninstalled package looks like. The subject is
that startup, so the module mirrors no source file.
"""

import textwrap
from pathlib import Path

import django_mcpz
import pytest
from django.template.loader import get_template
from django.urls import reverse

ASSISTANT_PATH = "/account/assistant/"

SCRIPT = textwrap.dedent(
    """
    import json
    import sys

    sys.modules["django_mcpz"] = None

    import django

    django.setup()

    from django.apps import apps
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client
    from django.urls import NoReverseMatch, reverse

    import mvp_accounts  # noqa: F401

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("person", password="password")
    client = Client()
    client.force_login(user)

    account_center = client.get(reverse("account-center"))

    try:
        reverse("account_assistant")
        routed = True
    except NoReverseMatch:
        routed = False

    print(json.dumps({
        "mcp_installed": apps.is_installed("django_mcpz"),
        "app_installed": apps.is_installed("mvp_accounts.integrations.mcp"),
        "package_installed": apps.is_installed("mvp_accounts"),
        "assistant_routed": routed,
        "account_center": [account_center.status_code, account_center.content.decode()],
        "imported": sorted(
            name
            for name, module in sys.modules.items()
            if module is not None and name.split(".")[0] == "django_mcpz"
        ),
    }))
    """
)


@pytest.fixture(scope="module")
def result(run_in_subprocess) -> dict:
    return run_in_subprocess("tests.settings_without_mcp", SCRIPT)


class TestWithoutMcp:
    def test_the_subprocess_really_runs_without_django_mcpz(self, result) -> None:
        assert result["package_installed"]
        assert not result["mcp_installed"]
        assert not result["app_installed"]
        assert not result["assistant_routed"]

    def test_django_mcpz_was_not_imported(self, result) -> None:
        assert result["imported"] == []

    def test_the_account_center_renders(self, result) -> None:
        status, _page = result["account_center"]
        assert status == 200

    def test_the_account_center_has_no_assistant_entry(self, result) -> None:
        _status, page = result["account_center"]
        assert f'href="{ASSISTANT_PATH}"' not in page


class TestWithoutTheApp:
    def test_django_mcpzs_own_consent_template_is_the_one_found(self, settings) -> None:
        settings.INSTALLED_APPS = [
            app
            for app in settings.INSTALLED_APPS
            if app != "mvp_accounts.integrations.mcp"
        ]

        template = get_template("django_mcpz/oauth/authorize.html")

        assert Path(django_mcpz.__file__).parent in Path(template.origin.name).parents


class TestAccountCenterWithoutTheAppsUrls:
    def test_it_still_renders_with_no_assistant_entry(
        self, signed_in_client, settings
    ) -> None:
        settings.ROOT_URLCONF = "tests.urls_without_mcp"

        response = signed_in_client.get(reverse("account-center"))

        assert response.status_code == 200
        assert ASSISTANT_PATH not in response.content.decode()
