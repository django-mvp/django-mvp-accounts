"""The demo's MCP server: one tool that reads, one that changes."""

import msgspec

from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.server import MCPServer, ToolError

from mvp_accounts.integrations.mcp.access import may_change, refusal

server = MCPServer(
    name="django-mvp-accounts-demo",
    title="django-mvp-accounts demo",
    version="0.1.0",
    description="The demo project's account, for a person's own assistant.",
    auth=oauth_auth,
)


@server.tool(description="Who the assistant is connected as, and whether it may change anything.", read_only=True)
def whoami(request) -> dict:
    """Who the assistant is connected as, and whether it may change anything."""
    user = request.user
    return {"email": user.email, "name": user.get_full_name(), "may_change": may_change(request)}


class FirstName(msgspec.Struct):
    first_name: str


@server.tool(description="Change the person's first name.", input_schema=FirstName)
def set_first_name(request, params: FirstName) -> dict:
    """Change the person's first name."""
    first_name = params.first_name
    if not may_change(request):
        raise ToolError(refusal())
    request.user.first_name = first_name
    request.user.save(update_fields=["first_name"])
    return {"first_name": first_name}
