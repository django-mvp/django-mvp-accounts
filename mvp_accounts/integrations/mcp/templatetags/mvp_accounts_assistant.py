"""Template filters for the consent page."""

from django import template
from django_mcpz.oauth.models import Client

from mvp_accounts.integrations.mcp import connections

register = template.Library()


@register.filter
def client_source(client: Client, local: bool) -> str:
    """Where the client's name comes from: published, local or self_registered."""
    return connections.client_source(client, local=bool(local))


@register.filter
def publisher(client: Client) -> str:
    return connections.publisher(client)
