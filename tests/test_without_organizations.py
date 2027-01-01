"""What this package does without django-organizations.

It runs in a subprocess under ``tests/settings_without_organizations.py``:
whether a package can be imported is decided when Django starts, so the running
suite, which has django-organizations, cannot show its absence. It is made
unimportable before Django starts, which is what an uninstalled package looks
like. The subject is that startup, so the module mirrors no source file.
"""

import textwrap

import pytest

ORGANIZATIONS_PATH = "/account/organizations/"

SCRIPT = textwrap.dedent(
    """
    import json
    import sys

    sys.modules["organizations"] = None

    import django

    django.setup()

    from django.apps import apps
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client, RequestFactory
    from django.urls import NoReverseMatch, reverse

    import mvp_accounts  # noqa: F401
    from mvp.menus import AccountCenterMenu

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("person", password="password")
    client = Client()
    client.force_login(user)

    account_center = client.get(reverse("account-center"))

    request = RequestFactory().get(reverse("account-center"))
    request.user = user
    menu = AccountCenterMenu.process(request)
    visible = [
        entry.name
        for child in menu.visible_children
        for entry in child.visible_children
    ]

    try:
        reverse("account_organizations")
        routed = True
    except NoReverseMatch:
        routed = False

    print(json.dumps({
        "organizations_installed": apps.is_installed("organizations"),
        "package_installed": apps.is_installed("mvp_accounts"),
        "organizations_routed": routed,
        "menu_entries": visible,
        "account_center": [account_center.status_code, account_center.content.decode()],
        "imported": sorted(
            name
            for name, module in sys.modules.items()
            if module is not None and name.split(".")[0] == "organizations"
        ),
    }))
    """
)


@pytest.fixture(scope="module")
def result(run_in_subprocess) -> dict:
    return run_in_subprocess("tests.settings_without_organizations", SCRIPT)


class TestWithoutOrganizations:
    def test_the_subprocess_really_runs_without_django_organizations(
        self, result
    ) -> None:
        assert result["package_installed"]
        assert not result["organizations_installed"]
        assert not result["organizations_routed"]

    def test_django_organizations_was_not_imported(self, result) -> None:
        assert result["imported"] == []

    def test_the_account_center_renders(self, result) -> None:
        status = result["account_center"][0]
        assert status == 200

    def test_the_menu_builds_without_an_organisations_entry(self, result) -> None:
        assert result["menu_entries"]
        assert "organizations" not in result["menu_entries"]

    def test_the_account_center_links_to_no_organisation_page(self, result) -> None:
        page = result["account_center"][1]
        assert ORGANIZATIONS_PATH not in page
