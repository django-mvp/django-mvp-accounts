"""Template filters for the assistant pages."""

from collections.abc import Iterable

from django import template
from django_mcpz.oauth.models import Client

from mvp_accounts.integrations.mcp.clients import ClientKind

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
