"""The demo's MCP server: one tool that reads, one that changes."""

import msgspec
from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.server import MCPServer

server = MCPServer(
    name="django-mvp-accounts-demo",
    title="django-mvp-accounts demo",
    version="0.1.0",
    description="The demo project's account, for a person's own assistant.",
    auth=oauth_auth,
)


@server.tool(
    title="See who you are",
    description="Your name and email address.",
    read_only=True,
)
def whoami(request) -> dict:
    """Return who the assistant is connected as."""
    user = request.user
    return {"email": user.email, "name": user.get_full_name()}


class FirstName(msgspec.Struct):
    """The input of the tool that changes the first name."""

    first_name: str


@server.tool(
    title="Change your first name",
    description="Sets the first name on your profile.",
    input_schema=FirstName,
    read_only=False,
)
def set_first_name(request, params: FirstName) -> dict:
    """Change the person's first name."""
    request.user.first_name = params.first_name
    request.user.save(update_fields=["first_name"])
    return {"first_name": params.first_name}
