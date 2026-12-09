"""Template filters for the assistant pages."""

from collections.abc import Iterable

from django import template
from django.template import Context
from django_mcpz.oauth.models import Client

from mvp_accounts.integrations.mcp.clients import ClientKind
from mvp_accounts.integrations.mcp.servers import ConfiguredServer

register = template.Library()


@register.filter
def client_kind(client: Client, redirect_hosts: str | Iterable[str]) -> ClientKind:
    """Return the kind of a client approved with one host or a list of hosts."""
    if isinstance(redirect_hosts, str):
        redirect_hosts = [redirect_hosts]
    return ClientKind.of(client, redirect_hosts)


@register.filter
def publisher(client: Client) -> str:
    """Return the host a published client's ID is served from, else ``""``."""
    return ClientKind.publisher(client)


@register.simple_tag(takes_context=True)
def assistant_tools(context: Context, resource: str = "") -> list[dict]:
    """Return the tools a connected assistant can use for the signed-in person.

    Needs the request context processor. Only the tools whose permission lets
    this person in are returned, as the server lists them to an assistant.

    Args:
        context: The template context, which holds ``request``.
        resource: The address of the server, as the consent page carries it.
            The project's own server when empty.

    Returns:
        One dict per tool with ``title``, ``description`` and ``changes``.
    """
    return ConfiguredServer().tools(context["request"], resource)
