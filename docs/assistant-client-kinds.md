# The kinds of AI assistant client

The consent page and each connected assistant's row say where an assistant's name
comes from. `mvp_accounts.integrations.mcp.clients.ClientKind` decides it, and the
two places read the same answer through the `client_kind` template filter, so they
never disagree.

| Member | `source` | Meaning |
|---|---|---|
| `ClientKind.PUBLISHED` | `published` | The client's ID is the address of a document its own site publishes. |
| `ClientKind.LOCAL` | `local` | The client registered itself and sends the browser back to this computer. |
| `ClientKind.SELF_REGISTERED` | `self_registered` | The client registered itself and sends the browser to another site, so its name is only what it calls itself. |

`ClientKind.of(client, redirect_hosts)` returns the kind. A client is local only
when it has at least one redirect host and every one is a local host, those in
django-mcpz's `LOCAL_HOSTS` (`localhost`, `127.0.0.1` and `::1`). One remote host
among local ones makes it self-registered.

`ClientKind.publisher(client)` returns the host a published client's ID is served
from, and an empty string for any other client.

Each member has three properties a template reads:

- `source` is the value a template puts in its `data-source` attribute.
- `colour` is the badge's colour name, empty for the default.
- `icon` is the icon name to draw, mapped in `EASY_ICONS`.

In a template:

```django
{% load mvp_accounts_assistant %}
{% with kind=client|client_kind:redirect_host %}
  <c-badge variant="{{ kind.colour }}" data-source="{{ kind.source }}">
    <c-icon name="{{ kind.icon }}" />
  </c-badge>
{% endwith %}
```

The filter takes one host or a list of hosts. The `publisher` filter gives
`ClientKind.publisher(client)`.
