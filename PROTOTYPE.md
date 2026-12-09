# Prototype: AI assistant connections

This branch is a working prototype, never merged. It is the reference the
specifications and plans read.

## The idea

Standardise the OAuth consent page that django-mcpz shows when a person connects
their own AI assistant and give every project one standard place in the Account
Center for the assistant: what is connected, disconnecting and how to
connect, with the server's address. Only what django-mcpz itself supports.

It is an optional integration: an `mcp` extra and a
`mvp_accounts.integrations.mcp` app that a project loads only when it serves an
MCP server with django-mcpz.

## What it's based on

- **The consent page names the client and the website it connects through**
  (MCP specification, Security Best Practices, "Confused deputy problem": a
  consent page must identify the client and show its redirect URI). So the
  page shows the redirect host.
- **Self-asserted client metadata is not trusted** (RFC 7591, section 5:
  client metadata from dynamic registration is unverified and an authorization
  server should say so to the person). Nobody verifies a client. django-mcpz
  records how it identified itself (`Client.kind`) and whether it returns to
  the person's own computer (`redirect_is_local`). The badge says which of
  three it is and opens a short explanation when pressed:
  - **the publisher's host, green**, for a client whose ID is the HTTPS address
    of a metadata document. django-mcpz fetches that document from the address,
    checks that the document names the same address and only sends the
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
  when it was last used and one control that revokes everything at once.

## What was built

- `mvp_accounts/integrations/mcp/`
  - `connections.py`: connections read from django-mcpz's tables. A connection
    is a client with an access token that is live, or a refresh token that is
    unused and unexpired. Disconnecting revokes every token. Nothing else is
    written to django-mcpz's tables.
  - `menus.py`: an **Assistant** group in the Account Center with an
    **AI assistant** entry. The prototype runs on django-mvp 0.46, before the
    Account Center had sections. The build puts the entry in the
    `integrations` section instead (see Decisions).
  - Components:
    - `<c-mvp_accounts.assistant.connection>`: one connection as a
      `c-mvp.list.row`: a `c-avatar` with the name's first letter, the name, a `c-badge` in a `c-mvp.dropdown` that
      explains it, when it connected and was last active and Disconnect in
      the row's actions. Slots `badges`, `details`, `actions` and the default
      slot. `plain` draws it without actions.
  - Templates: django-mcpz's `base`, `authorize` and `error` on the project's
    entrance layout. `authorize` has an empty `consent.access` block inside its
    form. The Account Center page draws each row from
    `mvp_accounts/assistant/connection.html`, which a project overrides and
    extends to fill `connection.badges`, `connection.details`,
    `connection.actions` and `connection.extra`. A disconnect confirmation and
    the how-to-connect section.
- Settings: `MVP_ACCOUNTS_MCP_ENDPOINT`, the URL name of the project's MCP
  endpoint, `"mcp"` by default. The AI assistant page finds the server through
  it, for its address and its tools. (The prototype's code still calls it
  `MVP_ACCOUNTS_ASSISTANT["server_url_name"]`.)
- The project uses django-mcpz's own OAuth URLs, unchanged.
- Demo: `demo/assistant.py`, an MCP server with one tool that reads and one
  that changes, mounted at `/mcp`.
- Commits: `git log --oneline 24b4f77..prototype-assistant-connections`.
- Seed: `python manage.py seed_assistant_prototype`.
  - `regular.user@example.com`: four connections. Two are named Claude: one
    published by claude.ai and one that registered itself, returning to
    claude-connect.app. Also ChatGPT and Claude Code returning to localhost.
    Two more approvals are not connections and are not shown: one whose code
    was never exchanged and one whose tokens were revoked.
  - `regular.user2@example.com`: nothing connected.
  - Password `password` for both. The command prints consent-page links for a
    published, a self-registered and a local client and one that fails.

## Features

One new way, for a person and for a developer: **a person connects their own AI
assistant to their account on a project's site and sees and disconnects what
is connected.** Everything below is a story of that one feature. It owns no
models: it reads and revokes django-mcpz's own clients and tokens.

Stories, in build order:

1. **A developer adds assistant connections to a project.** The `mcp` extra,
   the `mvp_accounts.integrations.mcp` app placed ahead of `django_mcpz.oauth`,
   the URL include, the `MVP_ACCOUNTS_MCP_ENDPOINT` setting and the icon names.
   Includes the amendment to `CONSTITUTION.md` Article XIV.
2. **A person approves an assistant on the consent page.** django-mcpz's
   `authorize`, `base` and `error` templates on the entrance layout, with the
   badge and the "Connected through" line. Screens: the three consent pages
   and the error page below.
3. **A person sees the assistants connected to their account.** The AI
   assistant page, its entry in the Account Center's Integrations section, the connection
   row and its badge explanation, the empty state. Screens: the AI assistant
   page with connections and empty.
4. **A person disconnects an assistant.** The row's Disconnect action, the
   confirmation page and revoking every token. Screen: Disconnect.
5. **A person finds out how to connect an assistant.** Three steps in
   daisy-cotton's `c-steps`, the server address with Copy and the steps for
   Claude, ChatGPT and command-line tools.
6. **A person sees what a connected assistant can do.** The "What can my
   assistant do?" card on the AI assistant page and "What <assistant> will be
   able to do" on the consent page: each tool this person may use, with
   "Reads only" or "Makes changes". Read from the django-mcpz server's own
   tools and their permission checks, as its `tools/list` returns them.
7. **A developer extends a connection row or the consent page.** The
   `mvp_accounts/assistant/connection.html` blocks, the component's slots and
   the consent page's `consent.access` block, documented with an example.

**Depends on:** django-mcpz 1.2 or later and django-mvp 0.48.0 or later. The
update to django-mvp 0.48.0 is merged before the build starts
(https://github.com/django-mvp/django-mvp-accounts/pull/102). That release
brings:

- the list row's ⋯ menu with normal-size items for a mouse
  (https://github.com/django-mvp/django-mvp/pull/833).
- the Account Center's named sections, which the AI assistant entry goes in
  (https://github.com/django-mvp/django-mvp/pull/830).
- a breaking change: the mobile dock is removed.

## Resolve work outside the feature

- **Remove the `"dock"` renderer from the demo's settings**
  (`mvp.renderers.MobileFooterNavRenderer`), which django-mvp 0.48.0 no
  longer has. Not part of the feature: its own issue and resolve run.

## Shared pieces

- **Where a client's name comes from.** `connections.client_source()` and
  `Connection.source`, used by the row component
  (`cotton/mvp_accounts/assistant/connection.html`, the dropdown) and the
  consent page (`django_mcpz/oauth/authorize.html`, the badge). The rebuild
  keeps `c-badge` in the templates, as Sam decided. It puts each source's
  words, colour and icon in one mapping beside `client_source()`, so the two
  templates read the same values. Built in story 2, reused in story 3.
- **The connection row.** `<c-mvp_accounts.assistant.connection>` on
  `c-mvp.list.row`, used on the AI assistant page (through
  `mvp_accounts/assistant/connection.html`) and on the disconnect page with
  `plain`. Built in story 3, reused in story 4.
- **The list of tools.** The `assistant_tools` tag and
  `mvp_accounts/assistant/tools.html`, used on the AI assistant page and the
  consent page. Built in story 6.

## Duplication to remove

- `connections.LOCAL_HOSTS` repeats django-mcpz's `oauth.conf.LOCAL_HOSTS`.
  Import theirs.
- `views.redirect_label()` is unused. Drop it.
- The badge's three branches are written twice (see Shared pieces).

## The look

Every file below is ported into `main` at the same path and cleaned to the
repo's standards, never redrawn.

| File | Story |
|---|---|
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/base.html` | 2 |
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/authorize.html` | 2 |
| `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/error.html` | 2 |
| `mvp_accounts/integrations/mcp/templates/cotton/mvp_accounts/assistant/connection.html` | 3 |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/connection.html` | 3 |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/index.html` | 3 |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/disconnect.html` | 4 |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/how_to_connect.html` | 5 |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/tools.html` | 6 |

No stylesheet or script of its own: everything uses classes the packaged
stylesheet already emits.

Screens, after `python manage.py seed_assistant_prototype`, each checked at 390
and 1280 pixels wide:

| Screen | Address | Signed in as |
|---|---|---|
| AI assistant, with connections | `/account/assistant/` | regular.user |
| Badge explanation | `/account/assistant/`, press a badge | regular.user |
| Connect an assistant, What can my assistant do? | `/account/assistant/`, below the list | either |
| AI assistant, empty | `/account/assistant/` | regular.user2 |
| Disconnect | ⋯ then Disconnect on the claude-connect.app row | regular.user |
| Consent, published client | printed by the seed command | either |
| Consent, client that registered itself | printed by the seed command | either |
| Consent, local agent | printed by the seed command | either |
| Consent error | `/oauth/authorize?client_id=unknown-client&response_type=code` | either |

## Data model

No new models. The feature reads and writes only django-mcpz's
`oauth.Client`, `AuthorizationCode`, `AccessToken` and `RefreshToken`. It reads
which clients a person has and on Disconnect it sets `revoked_at` on that
person's tokens for one client.

## Decided on my own

- The consent page uses the project's entrance layout, the same as signing in,
  not the app shell. It is a page another app sends the person to.
- A connection is one per client, not one per approval. Approving the same
  client twice is still one connection and disconnecting it revokes both.
- Disconnecting goes through a confirmation page, like revoking an API token.
  The warning comes first, then the connection, then Cancel and Disconnect.
- One line under the list: "Disconnect any assistants you don't recognise."
- The demo's SQLite database runs in WAL mode with immediate transactions.
  allauth's user sessions write on every request and concurrent requests
  otherwise lock it.

## Faked or skipped

Each with the story that does it properly.

- **"Active" is when the client was last given a token,** not its last call.
  django-mcpz records no last use of an OAuth token. Story 3 either keeps this
  and words it honestly, or asks django-mcpz to record last use upstream.
- **The tool list reads `server._tools`,** a private attribute of django-mcpz's
  `MCPServer`. Story 6 reads it through django-mcpz's own `tools/list`
  handling instead. If that cannot work, Sam decides before anything is asked
  of django-mcpz upstream.
- **Tool titles** come from each tool's `title`. A project's tools need
  titles and descriptions written for the person, not the assistant. Story 6
  documents this.
- **No tests.** Every story writes its own. The browser checks used for the
  prototype are a guide to what to cover: the hidden approvals, the badge per
  source, disconnect revoking both tokens, the empty state, the consent pages.
- **No docs.** Story 1 documents the setup and the icon names. Story 7
  documents extending a row and the consent page.
- **The how-to-connect steps** for Claude, ChatGPT and command-line tools need
  checking against the current apps. Story 5.
- **The icon names** `assistant` (`bi-stars`), `plug`, `published`,
  `local-agent` and `disconnect` (`bi-plug`) are mapped only in the demo's
  settings. Story 1 documents them for projects.
- **No system check** for a `MVP_ACCOUNTS_MCP_ENDPOINT` that names no URL.
  Without one the how-to-connect section silently disappears. Story 5.
- **The demo's database settings** (WAL) are a demo fix. Story 1 decides
  whether the demo keeps them.

## Decisions

- 2026-12-08, Sam: an optional integration in this package, the same pattern
  as an extra and an `integrations/` module. No wrapper package around
  django-mcpz.
- 2026-12-08, Sam: no new models and only what django-mcpz supports. No
  Read-only or Read and change choice in this package: django-mcpz stores the
  scope and never checks it, so the choice needed a view in front of its
  authorize step, rewriting the scope on its token rows and a check in every
  tool. A project that wants it extends the row template and the consent
  page's `consent.access` block.
- 2026-12-08, Sam: each connection is a component a project can change or
  extend. Badges are `c-badge`, with no component of their own.
- 2026-12-08, Sam: no "Returns to" line on a row. The badge carries the host
  and explains itself when pressed. "Local agent", not "On this computer".
- 2026-12-09, Sam: the text says which website an assistant is "connected
  through". It never says it "reports back to" a site, because the assistant
  works from that website. The badge explanation says only what helps the
  person decide whether to keep it.
- 2026-12-08, Sam: the row's avatar is the name's first letter and the
  assistant icon is sparkles, not a robot. Disconnect uses the plug icon.
- 2026-12-09, Sam: "Active" uses Django's own time-since display, as it
  renders. No filter of the package's own. "Connected" shows the date. One help line under
  the list.
- 2026-12-09, Sam: the setting is `MVP_ACCOUNTS_MCP_ENDPOINT`, the MCP
  endpoint's URL name, `"mcp"` by default.
- 2026-12-09, Sam: removing the demo's `"dock"` renderer is not a story of
  this feature. It is its own resolve run.
- 2026-12-08, Sam: a log of the assistant's changes, with undo, is not in
  scope. A project that needs one builds it and adds its page to the
  Integrations section.
- 2026-12-09, Sam: every assistant entry in the Account Center goes in its
  `integrations` section ("Integrations"), from django-mvp 0.48.0. The
  package adds its AI assistant entry with
  `AccountCenterMenu.append(entry, section="integrations")`, with no
  Assistant group of its own. A project's own assistant pages go in the same
  section. The docs show how.
- 2026-12-09, Sam: the connect steps use daisy-cotton's `c-steps`. Menu paths
  are written with "›", as in Settings › Connectors › Add custom connector.
  Step 3 asks the assistant to list its tools, to confirm it is connected.
- 2026-12-09, Sam: a person sees what their assistant can do: a "What can my
  assistant do?" card on the AI assistant page listing every tool and the
  same list on the consent page.
- 2026-12-09, Sam: wording on the disconnect page ("loses access immediately
  everywhere it is connected"), the empty state ("allow it to control aspects
  of your account"), the consent warning ("Only allow access if you started
  this request") and the error page ("See more" in place of details for the
  assistant's developer).
- 2026-12-09, Sam: the prototype is accepted. The feature goes to
  orchestration.

## What it replaces

Nothing in this package. It changes the scope statement in `CONSTITUTION.md`,
Article XIV, which today says this package never deals with OAuth. The
integration issues no tokens: django-mcpz does. It draws the consent page and
lists the person's connections, as the package already does for allauth's
pages. Nothing is removed and no data is dropped.
