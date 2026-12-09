"""The mirror of ``mvp_accounts/integrations/mcp/menus.py``."""

import pytest
from django.urls import resolve, reverse
from mvp.menus import AccountCenterMenu

from tests.factories import UserFactory


@pytest.fixture
def processed_menu(rf, db):
    """The Account Center's menu processed for a signed-in person on a page."""

    def process(name: str):
        path = reverse(name)
        request = rf.get(path)
        request.user = UserFactory()
        request.resolver_match = resolve(path)
        return AccountCenterMenu.process(request)

    return process


def entry_of(menu, name: str):
    """Return the visible entry called ``name`` and the section it is drawn in."""
    for child in menu.visible_children:
        if child.name == name:
            return child, None
        for entry in child.visible_children:
            if entry.name == name:
                return entry, child
    raise AssertionError(f"no entry called {name}")


class TestAssistantEntry:
    def test_it_is_in_the_integrations_section_and_leads_to_the_page(
        self, processed_menu
    ) -> None:
        entry, section = entry_of(
            processed_menu("account-center"), "assistant_connections"
        )

        assert section.name == "section-integrations"
        assert entry.url == reverse("account_assistant")

    def test_it_is_current_on_the_assistant_page(self, processed_menu) -> None:
        entry, _section = entry_of(
            processed_menu("account_assistant"), "assistant_connections"
        )

        assert entry.selected

    def test_it_is_not_current_on_another_page(self, processed_menu) -> None:
        entry, _section = entry_of(
            processed_menu("account_email"), "assistant_connections"
        )

        assert not entry.selected

    def test_it_is_current_on_the_disconnect_page(self, rf, db) -> None:
        path = reverse("account_assistant_disconnect", args=[1])
        request = rf.get(path)
        request.user = UserFactory()
        request.resolver_match = resolve(path)

        menu = AccountCenterMenu.process(request)

        entry, _section = entry_of(menu, "assistant_connections")
        assert entry.selected
