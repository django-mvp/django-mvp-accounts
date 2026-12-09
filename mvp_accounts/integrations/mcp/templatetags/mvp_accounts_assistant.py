"""Template filters for the assistant pages."""

from urllib.parse import urlsplit

from django import template
from django_mcpz.oauth import discovery
from django.utils import timezone
from django.utils.translation import gettext, ngettext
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


@register.filter
def ago(moment) -> str:
    """How long ago, in its largest unit only: minutes, then hours, then days."""
    seconds = max(0, int((timezone.now() - moment).total_seconds()))
    minutes, hours, days = seconds // 60, seconds // 3600, seconds // 86400
    if days:
        return ngettext("%(count)d day ago", "%(count)d days ago", days) % {"count": days}
    if hours:
        return ngettext("%(count)d hour ago", "%(count)d hours ago", hours) % {"count": hours}
    if minutes:
        return ngettext("%(count)d minute ago", "%(count)d minutes ago", minutes) % {"count": minutes}
    return gettext("just now")


@register.simple_tag(takes_context=True)
def assistant_tools(context, resource: str = "") -> list[dict]:
    """The tools an assistant connected as this person can use.

    Read from the django-mcpz server at ``resource`` (the consent page's), or
    the project's own server. Only the tools whose permission lets this person
    in, as django-mcpz's tools/list does.
    """
    from mvp_accounts.integrations.mcp.views import mcp_server

    request = context["request"]
    server = discovery.resolve_mcp_server(urlsplit(resource).path) if resource else mcp_server()
    if server is None:
        return []
    tools = []
    for tool in server._tools.values():
        if not tool.permitted(request):
            continue
        definition = tool.definition
        annotations = definition.get("annotations") or {}
        tools.append({
            "title": definition.get("title") or annotations.get("title") or definition["name"].replace("_", " ").capitalize(),
            "description": definition.get("description", ""),
            "changes": not annotations.get("readOnlyHint", False),
        })
    return tools
