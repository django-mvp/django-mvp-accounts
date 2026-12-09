"""The mirror of the assistant template filters.

The source is ``mvp_accounts/integrations/mcp/templatetags/mvp_accounts_assistant.py``.
"""

from django.template import Context, Template

from mvp_accounts.integrations.mcp import servers
from mvp_accounts.integrations.mcp.clients import ClientKind
from tests.factories import UserFactory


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


class TestAssistantToolsTag:
    def request(self, rf):
        request = rf.get("/")
        request.user = UserFactory.build()
        return request

    def test_it_gives_the_projects_tools_for_the_person_in_the_request(
        self, rf, db
    ) -> None:
        output = render(
            "{% assistant_tools as tools %}"
            "{% for tool in tools %}{{ tool.changes }},{% endfor %}",
            request=self.request(rf),
        )

        assert output == "False,True,"

    def test_a_resource_names_the_server_to_list(self, rf, db, monkeypatch) -> None:
        asked = []
        monkeypatch.setattr(
            servers, "resolve_mcp_server", lambda path: asked.append(path)
        )

        output = render(
            "{% assistant_tools resource as tools %}{{ tools|length }}",
            request=self.request(rf),
            resource="http://testserver/elsewhere",
        )

        assert asked == ["/elsewhere"]
        assert output == "0"
