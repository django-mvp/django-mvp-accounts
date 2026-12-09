"""The mirror of the assistant template filters.

The source is ``mvp_accounts/integrations/mcp/templatetags/mvp_accounts_assistant.py``.
"""

from django.template import Context, Template

from mvp_accounts.integrations.mcp.clients import ClientKind


def render(source: str, **context) -> str:
    return Template("{% load mvp_accounts_assistant %}" + source).render(
        Context(context)
    )


class TestClientKindFilter:
    def test_it_gives_the_kind_for_one_redirect_host(self, registered_client) -> None:
        output = render(
            "{% with kind=client|client_kind:host %}{{ kind.source }}{% endwith %}",
            client=registered_client,
            host="localhost",
        )

        assert output == ClientKind.LOCAL.source

    def test_it_gives_the_kind_for_several_redirect_hosts(
        self, registered_client
    ) -> None:
        output = render(
            "{% with kind=client|client_kind:hosts %}{{ kind.source }}{% endwith %}",
            client=registered_client,
            hosts=["localhost", "other.example.org"],
        )

        assert output == "self_registered"

    def test_its_icon_and_colour_come_from_the_shared_mapping(
        self, published_client
    ) -> None:
        output = render(
            "{% with kind=client|client_kind:'x' %}"
            "{{ kind.icon }}|{{ kind.colour }}{% endwith %}",
            client=published_client,
        )

        assert output == f"{ClientKind.PUBLISHED.icon}|{ClientKind.PUBLISHED.colour}"


class TestPublisherFilter:
    def test_it_gives_the_publishing_host(self, published_client) -> None:
        output = render("{{ client|publisher }}", client=published_client)

        assert output == "assistant.example.com"

    def test_it_gives_nothing_for_a_self_registered_client(
        self, registered_client
    ) -> None:
        assert render("{{ client|publisher }}", client=registered_client) == ""
