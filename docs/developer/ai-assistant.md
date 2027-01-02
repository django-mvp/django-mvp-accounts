# AI assistant connections

A project that serves an MCP server with [django-mcpz](https://github.com/django-mvp/django-mcpz)
can let people connect their own AI assistant to it. This package adds an "AI assistant" page to
the Account Center, under the "Integrations" heading, and draws it in the project's own look.
Nothing changes for a project that does not turn it on.

To turn it on, install the `mcp` extra:

```bash
pip install "django-mvp-accounts[mcp]"
```

Add the app to `INSTALLED_APPS` ahead of `django_mcpz.oauth`, and include its URLs where the
Account Center lives:

```python
INSTALLED_APPS = [
    # ...
    "mvp_accounts",
    "mvp_accounts.integrations.mcp",
    "django_mcpz",
    "django_mcpz.oauth",
]

urlpatterns = [
    # ...
    path("account/assistant/", include("mvp_accounts.integrations.mcp.urls")),
]
```

The `account_assistant` route is the page itself, served by `AssistantView` to a signed-in
person. Anyone else is sent to sign in. Leave the URLs out and the Account Center simply has no
entry for it.

The `account_assistant_disconnect` route, `<pk>/disconnect/`, is served by `DisconnectView`. A
GET asks the person to confirm, and a POST disconnects the assistant and returns to the AI
assistant page with a success message. A connection that is not the signed-in person's, or does not
exist, is a 404.

The app looks for your MCP server by the URL name it is routed under, `mcp` unless you say
otherwise. Set `MVP_ACCOUNTS_MCP_ENDPOINT`, which `servers.ConfiguredServer.endpoint_name()` reads, when your
server has another name:

```python
MVP_ACCOUNTS_MCP_ENDPOINT = "assistant-server"
```

`manage.py check` warns when no URL has that name (`mvp_accounts_mcp.W001`), when the URL it names
is not an MCP server (`mvp_accounts_mcp.W002`), and when `django_mcpz.oauth` comes before
`mvp_accounts.integrations.mcp` in `INSTALLED_APPS` (`mvp_accounts_mcp.W003`), which would draw
django-mcpz's unstyled consent page instead of this one.

The page also has a "Connect an assistant" card. It gives the server's absolute address in a
read-only field with a copy button, the steps to add it, and instructions for Claude, ChatGPT and
command-line tools such as Claude Code, whose command adds the address. The card names the server
by its title, or by its name when it has no title. It appears only when the setting names a URL that
reverses, and the rest of the page is unchanged without it.

`mvp_accounts.integrations.mcp.servers.ConfiguredServer` is the server the setting names. Its
`details(request)` method returns the absolute `server_url` and the `server_title` the card shows,
or an empty dict when the setting names no URL.

The AI assistant page has a "What can my assistant do?" card, and the consent page has a collapsed
"What the assistant will be able to do" section. Each lists the server's tools, marked "Reads only"
or "Makes changes", with the tool's title and description. People read those words, so write each
tool's title and description for them. A tool with no title is named from its tool name. The lists
are drawn by the `<c-mvp_accounts.assistant.tools>` component from the `assistant_tools` tag, which
takes the consent page's `resource` or nothing, and which needs the request context processor.
`ConfiguredServer.tools(request, resource="")` returns the same list from code.

The list is what the server tells an assistant, asked for on behalf of the signed-in person. It is
shown only for a server whose access check the person's approval satisfies: one whose `auth` is
django-mcpz's `oauth_auth`, or `public`. For a server with any other `auth` the pages list no tools,
because the check they would skip is one the assistant's token may not pass, and a debug message
says so. This holds for the consent page, where the server comes from the request's `resource`
parameter, as much as for the AI assistant page.

For a server that is listed, `oauth_auth` is not applied to the listing, and there is no
`request.mcp_token`. Each tool's permission check runs against `request.user` and nothing else: the
listing request has no session and none of the attributes your middleware sets, so a permission
that reads one of them, such as the current organisation, or the token, leaves the whole list out.
A rule that should hide a tool belongs in that tool's permission, written in terms of the person.
No token is issued and nothing is written to django-mcpz's tables.

The page reads the signed-in person from the request, so `django.template.context_processors.request`
must be in your template engine's `context_processors`. django-mvp's own setup already has it.

The pages draw five icon names, which you map to your icon pack in `EASY_ICONS`. `warning` and
`copy` are names the package and django-mvp already document, so they need nothing more:

| Name | Where it is drawn |
|---|---|
| `assistant` | The Account Center entry, the connected assistants card, its empty state and the consent page |
| `plug` | The card that says how to connect an assistant |
| `tools` | The card that says what a connected assistant can do |
| `local-agent` | The badge on a program running on the person's own computer |
| `disconnect` | The Disconnect action on each connected assistant and on its confirmation page |

```python
EASY_ICONS = {
    "default": {
        # ...
        "icons": {
            "assistant": "bi bi-stars",
            "plug": "bi bi-plug",
            "tools": "bi bi-tools",
            "local-agent": "bi bi-terminal",
            "disconnect": "bi bi-plug",
        },
    },
}
```

An assistant counts as connected while the person holds a token from it that has not been revoked
or expired. A connection shows when it was connected, which is when the earliest approval that
still stands behind one of those tokens was completed (when no approval remains, the time the
earliest of the tokens was issued), and when it was last active. django-mcpz does not record each time a token is used, so "last active"
is when the person's newest token from that assistant was issued, which is when the assistant last
signed in or refreshed. It can be later than the assistant's last request and never earlier.

`mvp_accounts.integrations.mcp.connections.Connection` is one connected assistant.
`Connection.for_user(user)` returns the person's connections, newest first, and
`Connection.get(user, pk)` returns the one to the client with that key, or `None`. A connection has
the `client`, its `name` (the host it returns to when it gave none), `kind`, `publisher`,
`redirect_hosts`, `connected_at` and `last_active_at`. A client counts when the person holds an
unrevoked, unexpired access token from it, or an unrevoked, unused, unexpired refresh token. It is
found from those tokens, so it is still listed, and can still be disconnected, after something
else deletes the authorization code it was issued from.
`connection.disconnect()` revokes, in one transaction, every access and refresh token the client
holds for that person, and expires any approval of the person's that the assistant has not yet
exchanged, so it cannot be swapped for tokens afterwards. A token that was already revoked keeps
its first time, tokens and approvals of other clients and of other people are not touched, and
nothing else is written. The assistant's next request is refused and its refresh token can no
longer be exchanged.

The page lists each connection as a row, drawn by the `<c-mvp_accounts.assistant.connection>`
component, which takes the connection as `:connection`. Its slots are `badges`, for more badges
after the name, `details`, for more facts on the row's last line, and `actions`, for more actions
before Disconnect. What you put in the component without a slot goes under the row's facts. Pass
`plain` to draw the row without its actions. "Connected" shows the date and time the assistant connected and "Active" shows Django's time since
display, `timesince`. The full moment is in each `<time>` element's `datetime` attribute. The badge
button's accessible name is "About <name>'s connection".

To add to every row, override `mvp_accounts/assistant/connection.html` in your project and extend
it, as shown under "Extend the AI assistant pages" below.

The app also draws django-mcpz's consent page and its error page on your entrance layout, so a
person who is sent to approve an assistant sees a page like the sign-in page. The consent page names
the assistant, where its name comes from (published by its own site, a program on the person's
computer, or a name the assistant gave itself) and the address the browser goes back to. An assistant
whose name a website published is drawn in a neutral colour with no mark of approval, because anyone
who owns a domain can publish any name; every assistant that is not a local program comes with a
warning to allow access only if the person started the request. The page shows the scope the
assistant asked for when it sent one, and a "Not you? Sign out" button that signs the person out and
brings them back to the same request. It posts the person's choice to django-mcpz, which handles it.
The error page links to the AI assistant page.

`mvp_accounts.integrations.mcp.clients.ClientKind` decides where an assistant's name comes from, and
the consent page and each connection's row read the same answer. `ClientKind.of(client,
redirect_hosts)` returns `PUBLISHED` for a client whose ID is the address of a document its own site
publishes, `LOCAL` for one that registered itself and returns only to hosts django-mcpz counts as
local (`localhost`, `127.0.0.1`, `::1`), and `SELF_REGISTERED` for any other. A client with no
redirect host is self-registered. `ClientKind.publisher(client)` returns the host that serves a
published client's document.

A project that offers a choice of access fills the `consent.access` block, which sits inside the
form. Whatever the block holds is posted with the Allow and Don't allow buttons, and your server
decides what to do with it. The example is under "Extend the AI assistant pages" below.

## Extend the AI assistant pages

Each example below is the one the package's tests run against a project of their own.

### Add to every connection row

Override `mvp_accounts/assistant/connection.html` in your project and extend it. The blocks are
`connection.badges`, `connection.details`, `connection.actions` and `connection.extra`. They fill
the row component's `badges`, `details` and `actions` slots and its default slot. Disconnect stays
on every row, after what you add to `connection.actions`.

```django
{% extends "mvp_accounts/assistant/connection.html" %}
{% block connection.badges %}<span data-project-badge>Read-only</span>{% endblock connection.badges %}
{% block connection.details %}<span data-project-detail>Region: EU</span>{% endblock connection.details %}
{% block connection.actions %}<a href="/support/" data-project-action>Report a problem</a>{% endblock connection.actions %}
{% block connection.extra %}<p data-project-extra>Ask your administrator for help.</p>{% endblock connection.extra %}
```

### Use the connection row on your own page

The row is the `<c-mvp_accounts.assistant.connection>` component, which takes the connection as
`:connection`. Fill its slots. Pass `plain` to leave out the actions, Disconnect and the `actions`
slot with them:

```django
<c-mvp_accounts.assistant.connection :connection="connection">
  <c-slot name="badges"><span data-project-badge>Read-only</span></c-slot>
  <c-slot name="details"><span data-project-detail>Region: EU</span></c-slot>
  <c-slot name="actions"><a href="/support/" data-project-action>Report a problem</a></c-slot>
  <p data-project-extra>Ask your administrator for help.</p>
</c-mvp_accounts.assistant.connection>
```

### Add a choice to the consent page

Extend django-mcpz's consent page in your own `templates/django_mcpz/oauth/authorize.html` and fill
`consent.access`, which is inside the form:

```django
{% extends "django_mcpz/oauth/authorize.html" %}
{% block consent.access %}
  <select name="level" data-project-access>
    <option value="read">Read only</option>
    <option value="write">Read and write</option>
  </select>
{% endblock consent.access %}
```

django-mcpz's authorize view reads only the `decision` field and ignores every other field in the
form. The `level` field above is therefore not access control. A project that offers a choice must
read the field in its own view, placed in front of django-mcpz's authorize URL, and enforce the
choice in its own tool permissions.

### Add a page to the Integrations section

Append your own entry to the Account Center's menu, in the section the AI assistant entry is in:

```python
from mvp.menus import AccountCenterMenu

from mvp_accounts.menus import AccountEntry

AccountCenterMenu.append(
    AccountEntry(
        name="project_page",
        view_name="project-page",
        extra_context={"label": "Project page", "icon": "assistant"},
    ),
    section="integrations",
)
```

Without django-mcpz installed, and without the app in `INSTALLED_APPS`, the package imports, the
Account Center renders and nothing about assistants appears.
