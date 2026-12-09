# Prototype: AI assistant connections

This branch is a working prototype, never merged. It is the reference the
specifications and plans read.

## The idea

Standardise the OAuth consent page that django-mcpz shows when a person connects
their own AI assistant, and give every project one standard place in the Account
Center for the assistant: what is connected, disconnecting, and how to
connect, with the server's address. Only what django-mcpz itself supports.

It is an optional integration: an `mcp` extra and a
`mvp_accounts.integrations.mcp` app that a project loads only when it serves an
MCP server with django-mcpz.

## What it's based on

- **The consent page names the client, shows where it returns to and what it
  may do** (MCP specification, Security Best Practices, "Confused deputy
  problem": a consent page must identify the client and show its redirect URI
  and the requested scopes). So the page shows the redirect host.
- **Self-asserted client metadata is not trusted** (RFC 7591, section 5:
  client metadata from dynamic registration is unverified, and an authorization
  server should say so to the person). Nobody verifies a client. django-mcpz
  records how it identified itself (`Client.kind`) and whether it returns to
  the person's own computer (`redirect_is_local`). The badge says which of
  three it is, and opens a short explanation when pressed:
  - **the publisher's host, green**, for a client whose ID is the HTTPS address
    of a metadata document. django-mcpz fetches that document from the address,
    checks that the document names the same address, and only sends the
    browser to a redirect address the document lists. Posing as claude.ai
    would mean serving a file from claude.ai.
  - **"Local agent"**, for a client that returns to localhost: an app running
    on the computer the person connected it from, such as a command-line
    agent.
  - **the redirect host, amber with a warning sign**, for a client that
    registered itself and returns to another site. Its name is the one it gave.
    The code only ever goes to that host, so the host is what tells a real app
    from a look-alike.
- **Connected apps pages** (GitHub's Authorized OAuth Apps, Google's
  third-party apps with account access): each app with when it was granted,
  when it was last used, and one control that revokes everything at once.

## What was built

- `mvp_accounts/integrations/mcp/`
  - `connections.py`: connections read from django-mcpz's tables. A connection
    is a client with an access token that is live, or a refresh token that is
    unused and unexpired. Disconnecting revokes every token. Nothing else is
    written to django-mcpz's tables.
  - `menus.py`: an **Assistant** group in the Account Center with an
    **AI assistant** entry. A project adds its own assistant pages to the
    group by name.
  - Components:
    - `<c-mvp_accounts.assistant.connection>`: one connection as a
      `c-mvp.list.row`: a `c-avatar` with the name's first letter, the name, a `c-badge` in a `c-mvp.dropdown` that
      explains it, when it connected and was last active, and Disconnect in
      the row's actions. Slots `badges`, `details`, `actions` and the default
      slot. `plain` draws it without actions.
  - Templates: django-mcpz's `base`, `authorize` and `error` on the project's
    entrance layout. `authorize` has an empty `consent.access` block inside its
    form. The Account Center page draws each row from
    `mvp_accounts/assistant/connection.html`, which a project overrides and
    extends to fill `connection.badges`, `connection.details`,
    `connection.actions` and `connection.extra`. A disconnect confirmation and
    the how-to-connect section.
- Settings: `MVP_ACCOUNTS_ASSISTANT = {"server_url_name": ...}`.
- The project uses django-mcpz's own OAuth URLs, unchanged.
- Demo: `demo/assistant.py`, an MCP server with one tool that reads and one
  that changes, mounted at `/mcp`.
- Seed: `python manage.py seed_assistant_prototype`.
  - `regular.user@example.com`: four connections. Two are named Claude: one
    published by claude.ai, and one that registered itself, returning to
    claude-connect.app. Also ChatGPT, and Claude Code returning to localhost.
    Two more approvals are not connections and are not shown: one whose code
    was never exchanged, and one whose tokens were revoked.
  - `regular.user2@example.com`: nothing connected.
  - Password `password` for both. The command prints consent-page links for a
    published, a self-registered and a local client, and one that fails.

## Screens

| Screen | Address | Signed in as |
|---|---|---|
| AI assistant, with connections | `/account/assistant/` | regular.user |
| AI assistant, empty | `/account/assistant/` | regular.user2 |
| Disconnect | `/account/assistant/<id>/disconnect/` | regular.user |
| Consent, published client | printed by the seed command | either |
| Consent, client that registered itself | printed by the seed command | either |
| Consent, app on this computer | printed by the seed command | either |
| Consent error | `/oauth/authorize?client_id=unknown-client&response_type=code` | either |

All checked at 390 and 1280 pixels wide.

## The look

| File | Where it lands |
|---|---|
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/base.html` | same path |
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/authorize.html` | same path |
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/error.html` | same path |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/index.html` | same path |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/connection.html` | same path |
| `mvp_accounts/integrations/mcp/templates/cotton/mvp_accounts/assistant/connection.html` | same path |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/how_to_connect.html` | same path, probably a Cotton component |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/disconnect.html` | same path |

## Decided on my own

- The consent page uses the project's entrance layout, the same as signing in,
  not the app shell. It is a page another app sends the person to.
- A connection is one per client, not one per approval. Approving the same
  client twice is still one connection, and disconnecting it revokes both.
- Disconnecting goes through a confirmation page, like revoking an API token.
  The warning comes first, then the connection, then Cancel and Disconnect.
- "Active" shows one unit only: minutes under an hour, hours under a day, then
  days.
- One line under the list: "Disconnect any assistants you don't recognise."
- The demo's SQLite database runs in WAL mode with immediate transactions.
  allauth's user sessions write on every request, and concurrent requests
  otherwise lock it.

## Faked or skipped

- The how-to-connect steps for Claude, ChatGPT and command-line tools need
  checking against the current clients.
- The icon names `assistant` (`bi-stars`), `plug`, `published`, `local-agent` and
  `disconnect` (`bi-plug`)
  are mapped in the demo's settings. The rebuild documents them for projects.
- No tests, no docs.
- The row's actions menu uses large items in the mouse dropdown. That comes
  from django-mvp's list row and is fixed there:
  https://github.com/django-mvp/django-mvp/issues/832

## Decisions

- 2026-12-08, Sam: an optional integration in this package, the same pattern
  as an extra and an `integrations/` module. No wrapper package around
  django-mcpz.
- 2026-12-08, Sam: no new models, and only what django-mcpz supports. No
  Read-only or Read and change choice in this package: django-mcpz stores the
  scope and never checks it, so the choice needed a view in front of its
  authorize step, rewriting the scope on its token rows, and a check in every
  tool. A project that wants it extends the row template and the consent
  page's `consent.access` block.
- 2026-12-08, Sam: each connection is a component a project can change or
  extend. Badges are `c-badge`, with no component of their own. No "Returns
  to" line on a row: the badge carries the host, and pressing it explains.
  "Local agent", not "On this computer". "Connected through" wherever the
  redirect host is named: the assistant works from that website. The row's avatar is the name's first letter, and the
  assistant icon is sparkles, not a robot.
- 2026-12-08, Sam: a log of the assistant's changes, with undo, is not in
  scope. A project that needs one builds it and adds its page to the
  Assistant group.

## What it replaces

Nothing in this package. It changes the scope statement in `CONSTITUTION.md`,
Article XIV, which today says this package never deals with OAuth. The
integration issues no tokens: django-mcpz does. It draws the consent page and
lists the person's connections, as the package already does for allauth's
pages.
