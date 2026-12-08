"""Template tags for the assistant pages."""

from urllib.parse import urlsplit

from django import template
from django_mcpz.oauth.models import Client

from mvp_accounts.integrations.mcp.access import wording

register = template.Library()


@register.simple_tag
def assistant_wording(key: str) -> str:
    """The project's sentence for a choice on the consent page."""
    return wording(key)


@register.filter
def self_registered(client: Client) -> bool:
    return client.kind == Client.Kind.REGISTERED


@register.filter
def publisher(client: Client) -> str:
    """The host a verified client's metadata document is served from."""
    return urlsplit(client.client_id).hostname or ""
