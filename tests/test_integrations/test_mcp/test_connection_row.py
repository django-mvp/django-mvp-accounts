"""The connection row: a component and the template that extends it.

The subject is two templates, ``cotton/mvp_accounts/assistant/connection.html``
and ``mvp_accounts/assistant/connection.html``, so the module mirrors no source
file.
"""

from datetime import datetime

import pytest
from bs4 import BeautifulSoup
from django.template import engines
from django.template.loader import render_to_string

from mvp_accounts.integrations.mcp.connections import Connection
from tests.factories import UserFactory, approve, issue

COMPONENT = "<c-mvp_accounts.assistant.connection :connection='connection' {attrs}>"
EXTENDING = (
    '{% extends "mvp_accounts/assistant/connection.html" %}'
    "{% block connection.badges %}<i data-badge></i>{% endblock %}"
    "{% block connection.details %}<i data-detail></i>{% endblock %}"
    "{% block connection.actions %}<i data-action></i>{% endblock %}"
    "{% block connection.extra %}<i data-extra></i>{% endblock %}"
)


def soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


@pytest.fixture
def connection(db, published_client):
    person = UserFactory()
    issue(approve(person, published_client))
    return Connection.for_user(person)[0]


class TestConnectionComponent:
    def test_it_draws_one_row_for_the_connection(self, render, connection) -> None:
        html = render(COMPONENT.format(attrs="/>"), connection=connection)

        [row] = soup(html).select("[data-connection]")
        assert row["id"] == f"connection-{connection.pk}"

    def test_the_row_says_what_kind_of_assistant_it_is(
        self, render, connection
    ) -> None:
        html = render(COMPONENT.format(attrs="/>"), connection=connection)

        assert soup(html).select_one("[data-source]")["data-source"] == "published"
        assert soup(html).select_one("[data-source-detail]")

    def test_the_row_says_when_it_connected_and_was_last_active(
        self, render, connection
    ) -> None:
        html = render(COMPONENT.format(attrs="/>"), connection=connection)

        times = soup(html).select("[data-connected] time, [data-active] time")
        assert [datetime.fromisoformat(t["datetime"]) for t in times] == [
            connection.connected_at,
            connection.last_active_at,
        ]

    def test_the_badge_button_is_named_for_the_assistant(
        self, render, connection
    ) -> None:
        html = render(COMPONENT.format(attrs="/>"), connection=connection)

        button = soup(html).select_one("[data-source] button")
        assert connection.name in button["aria-label"]

    def test_it_offers_disconnect(self, render, connection) -> None:
        html = render(COMPONENT.format(attrs="/>"), connection=connection)

        assert soup(html).select("[data-disconnect]")

    def test_plain_leaves_out_the_actions(self, render, connection) -> None:
        html = render(COMPONENT.format(attrs="plain />"), connection=connection)

        assert not soup(html).select("[data-disconnect]")

    def test_each_slot_lands_in_the_row(self, render, connection) -> None:
        source = (
            COMPONENT.format(attrs=">")
            + '<c-slot name="badges"><i data-badge></i></c-slot>'
            + '<c-slot name="details"><i data-detail></i></c-slot>'
            + '<c-slot name="actions"><i data-action></i></c-slot>'
            + "<i data-default></i></c-mvp_accounts.assistant.connection>"
        )

        row = soup(render(source, connection=connection)).select_one(
            "[data-connection]"
        )

        for hook in ("badge", "detail", "action", "default"):
            assert row.select(f"[data-{hook}]"), hook


class TestConnectionTemplate:
    def test_it_draws_the_row_with_nothing_added(self, connection) -> None:
        html = render_to_string(
            "mvp_accounts/assistant/connection.html", {"connection": connection}
        )

        assert soup(html).select("[data-connection]")

    def test_a_template_that_extends_it_fills_each_block(self, connection) -> None:
        template = engines["django"].from_string(EXTENDING)

        row = soup(template.render({"connection": connection})).select_one(
            "[data-connection]"
        )

        for hook in ("badge", "detail", "action", "extra"):
            assert row.select(f"[data-{hook}]"), hook
