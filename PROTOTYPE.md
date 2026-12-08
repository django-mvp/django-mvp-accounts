# Prototype: AI assistant connections

This branch is a working prototype, never merged. It is the reference the
specifications and plans read.

## The idea

Standardise the OAuth consent page that django-mcpz shows when a person connects
their own AI assistant, and give every project one standard place in the Account
Center for the assistant: what is connected, what each may do, disconnecting,
and how to connect, with the server's address.

It is an optional integration: an `mcp` extra and a
`mvp_accounts.integrations.mcp` app that a project loads only when it serves an
MCP server with django-mcpz.

## What it's based on

- **The consent page names the client, shows where it returns to and what it
  may do** (MCP specification, Security Best Practices, "Confused deputy
  problem": a consent page must identify the client and show its redirect URI
  and the requested scopes). So the page shows the redirect host and the choice.
- **Self-asserted client metadata is not trusted** (RFC 7591, section 5:
  client metadata from dynamic registration is unverified, and an authorization
  server should say so to the person). So a client that registered itself is
  badged "Not verified", with a warning on the consent page. A client known by
  its metadata document's address is shown with that host.
- **Least privilege by default** (OAuth 2.0 Security Best Current Practice,
  RFC 9700, section 2.3: restrict tokens to the minimum). So Read-only is
  preselected.
- **Connected apps pages** (GitHub's Authorized OAuth Apps, Google's
  third-party apps with account access): each app with when it was granted,
  when it was last used and what it may do, and one control that revokes
  everything at once.

## What was built

- `mvp_accounts/integrations/mcp/`
  - `views.authorize`: django-mcpz's authorize view with the person's choice
    written as the request's scope when they press Allow. django-mcpz 1.2.0
    takes the scope from the query string and copies a code's scope onto every
    token (`oauth/views.py`, `issue_tokens`), including tokens from refreshes.
    Verified in the installed package and by a real tool call.
  - `oauth_urls.py`: django-mcpz's authorization server URLs, with that view
    on `authorize`. A project includes it in place of `django_mcpz.oauth.urls`.
  - `connections.py`: connections read from django-mcpz's tables. A connection
    is a client with an access token that is live, or a refresh token that is
    unused and unexpired. Changing access rewrites the scope on every live
    token; disconnecting revokes every token.
  - `access.py`: the two scopes (`read`, `read write`), `may_change(request)`
    for tools, and `refusal()`, the error text that says where to turn
    changing on.
  - `menus.py`: an **Assistant** group in the Account Center with an
    **AI assistant** entry. A project adds its own assistant pages to the
    group by name.
  - Templates: django-mcpz's `base`, `authorize` and `error` on the project's
    entrance layout. The Account Center page, a disconnect confirmation, and
    the how-to-connect section.
- Settings: `MVP_ACCOUNTS_ASSISTANT = {"server_url_name": ..., "wording":
  {"read_only": ..., "change": ...}}`. The project writes the Read-only
  sentence.
- Demo: `demo/assistant.py`, an MCP server with one tool that reads and one
  that changes, mounted at `/mcp`.
- Seed: `python manage.py seed_assistant_prototype`.
  - `regular.user@example.com`: four connections. Two are named Claude: one
    verified, returning to claude.ai, and one that registered itself, returning
    to claude-connect.app. Also ChatGPT, and Claude Code returning to
    localhost. Two more approvals are not connections and are not shown: one
    whose code was never exchanged, and one whose tokens were revoked.
  - `regular.user2@example.com`: nothing connected.
  - Password `password` for both. The command prints consent-page links for a
    verified, an unverified and a local client, and one that fails.

## Screens

| Screen | Address | Signed in as |
|---|---|---|
| AI assistant, with connections | `/account/assistant/` | regular.user |
| AI assistant, empty | `/account/assistant/` | regular.user2 |
| Disconnect | `/account/assistant/<id>/disconnect/` | regular.user |
| Consent, verified client | printed by the seed command | either |
| Consent, unverified client | printed by the seed command | either |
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
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/how_to_connect.html` | same path, probably a Cotton component |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/disconnect.html` | same path |
| `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/styles.html` | the package's stylesheet |

## Decided on my own

- The consent page uses the project's entrance layout, the same as signing in,
  not the app shell. It is a page another app sends the person to.
- A connection is one per client, not one per approval. Approving the same
  client twice is still one connection, and disconnecting it revokes both.
- Changing access takes effect on the assistant's next call. The radio buttons
  save as soon as one is chosen, with a Save button when scripts are off.
- Disconnecting goes through a confirmation page, like revoking an API token.
- Verified clients show the host their metadata document is served from.
- Two connections with the same name get a line saying they are told apart by
  where they return to.
- The scopes are `read` and `read write`.

## Faked or skipped

- **The authorize view sits in front of django-mcpz's.** django-mcpz has no
  way for the consent form to set the scope. The rebuild either keeps this
  small view or asks django-mcpz upstream for consent-chosen scopes.
- The how-to-connect steps for Claude, ChatGPT and command-line tools need
  checking against the current clients.
- The icon names `assistant` and `plug` are mapped in the demo's settings. The
  rebuild documents them for projects.
- Styles the packaged stylesheet does not emit are in an inline `<style>`.
- No tests, no docs, no system check for the Read-only wording setting.

## Decisions

- 2026-12-08, Sam: an optional integration in this package, the same pattern
  as an extra and an `integrations/` module. No wrapper package around
  django-mcpz.
- 2026-12-08, Sam: no new models. The choice is the OAuth scope on the
  authorization code.
- 2026-12-08, Sam: a log of the assistant's changes, with undo, is not in
  scope. A project that needs one builds it and adds its page to the
  Assistant group.

## What it replaces

Nothing in this package. It changes the scope statement in `CONSTITUTION.md`,
Article XIV, which today says this package never deals with OAuth. The
integration issues no tokens: django-mcpz does. It draws the consent page and
lists the person's connections, as the package already does for allauth's
pages.
