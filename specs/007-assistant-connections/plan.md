# Implementation Plan: AI assistant connections

**Branch**: `007-assistant-connections` · **Spec**: [spec.md](spec.md) · **Research**: [research.md](research.md) · **Tasks**: [tasks.md](tasks.md)

## Summary

An optional app, `mvp_accounts.integrations.mcp`, for a project that serves an MCP server with
django-mcpz. It draws django-mcpz's consent, base and error pages on the project's entrance layout,
adds an AI assistant page to the Account Center's Integrations section, and reads and revokes a
person's connections from django-mcpz's own tables. It adds no model and no migration.

The look is carried across from the prototype branch `origin/prototype-assistant-connections`:
every template listed under "The look" below is copied to the same path (two move, see *Where the
look moves*) and cleaned to the repository's standards. The code behind the screens (the
connection queries, the views, the template tags, the menu) is rebuilt test-first, using the
prototype's code as the record of what the screens need.

## Technical Context

- Python 3.12 or later, Django 5.2 to 6.1, django-mvp 0.48 (the Account Center's `integrations`
  section and `AccountCenterMenu.append(entry, section=...)`), django-cotton, daisy-cotton.
- New optional dependency: `django-mcpz>=1.2,<2`, as the `mcp` extra and in the dev group.
- Tests: pytest and pytest-django, `tests/test_mcp/` for this feature, factories in
  `tests/factories.py`. Standards: `docs/contributing/standards/testing.md`, `django.md`.
- No stylesheet and no script of its own: everything uses classes the packaged stylesheet emits.
  The copy control is django-mvp's own.

## Constitution Check

| Article | Holds because |
|---|---|
| I Testing | Every task is red, green, refactor. No test asserts wording, a class, an icon, a width or a layout. Rows are found by `data-` attributes the templates already carry, forms by field name, links by `href`, messages by level. |
| II Simplicity | One new dependency, optional, with its justification in research and the ADR. No wrapper over django-mcpz. |
| III Anti-abstraction | One mapping of what each kind of client displays, because the consent page and the row both read it (a present second use). No base class. |
| XIII Optional dependencies | The app is absent unless added to `INSTALLED_APPS`; the package imports and the Account Center builds without django-mcpz (T003 tests it with settings that lack it). |
| XIV Scope | Amended by T006 (FR-003): the package may draw the consent page and list and revoke connections. It still issues no token. |

## The look

Each file is copied from `origin/prototype-assistant-connections` with `git show` and then cleaned.
None is redrawn. Markup, order and copy stay as the prototype has them except where this plan
says so.

| File (under `mvp_accounts/integrations/mcp/templates/`) | Story | What changes in the copy |
|---|---|---|
| `django_mcpz/oauth/base.html` | 2 | nothing |
| `django_mcpz/oauth/authorize.html` | 2 | the badge reads the shared mapping (T007); the tools block is added in story 6; the "Connected through" line reads `redirect_host`; `consent.access` block stays inside the form |
| `django_mcpz/oauth/error.html` | 2 | nothing |
| `cotton/mvp_accounts/assistant/connection.html` | 3 | the dropdown reads the shared mapping; the `ago` filter becomes `timesince` |
| `mvp_accounts/assistant/connection.html` | 3 | `ago` becomes `timesince` |
| `mvp_accounts/assistant/index.html` | 3 | comment rewritten to name the Integrations section; each story restores its own part of the file (see *Story order*) |
| `mvp_accounts/assistant/disconnect.html` | 4 | nothing |
| `cotton/mvp_accounts/assistant/how_to_connect.html` | 5 | moved from `mvp_accounts/assistant/` (see below) |
| `cotton/mvp_accounts/assistant/tools.html` | 6 | moved from `mvp_accounts/assistant/` (see below) |

**Where the look moves.** `how_to_connect.html` and `tools.html` are drawn from the AI assistant
page with `{% include %}` in the prototype. The repository's Django standard (section 6) says a
reused piece of template in a Cotton repository is a component, never an include partial, so both
become components with the same markup: `<c-mvp_accounts.assistant.tools :tools="tools" />` (used
on two pages) and `<c-mvp_accounts.assistant.how-to-connect :server_url=... />`. Their markup is
unchanged, so the screens are identical. `mvp_accounts/assistant/connection.html` stays an
included template: FR-019 makes it the file a project overrides and extends, which a component
cannot offer.

## Design

### Package layout

`mvp_accounts/integrations/__init__.py`, `mvp_accounts/integrations/mcp/` with `__init__.py`,
`apps.py` (label `mvp_accounts_mcp`), `checks.py`, `clients.py`, `connections.py`, `menus.py`,
`servers.py`, `urls.py`, `views.py`, `templatetags/mvp_accounts_assistant.py` and `templates/`.
No name starts with an underscore.

### Setting and check (story 1)

`MVP_ACCOUNTS_MCP_ENDPOINT`, a URL name, default `"mcp"`, read by one function in `servers.py`. A
Django system check registered in `checks.py` and connected in `AppConfig.ready` warns when the
name does not reverse (FR-004).

### Kinds of client (story 2)

`clients.py` holds `client_kind(client, redirect_hosts)` returning one of three members of a
`ClientKind` enum, and one mapping from each member to what it displays (the badge's words, its
colour name, its icon name, the explanation heading). `LOCAL_HOSTS` is imported from
`django_mcpz.oauth.conf`. The consent page and the row component both read the mapping through
one template filter, so the two never disagree (FR-007, SC-003). The prototype's three-branch
badge, written twice, becomes one mapping.

### Connections (story 3)

`connections.py` builds `Connection` objects from django-mcpz's `AccessToken`, `RefreshToken` and
`AuthorizationCode`, with the filter in research: a client counts when the person holds an
unrevoked, unexpired access token or an unrevoked, unused, unexpired refresh token. One per client,
newest first. `connected_at` is the first approval completed; `last_active_at` is the person's
newest token's `created_at`. The prototype's private `live_tokens` helper keeps the same logic
under a public name.

### Views and URLs (stories 1, 3, 4)

`AssistantView` and `DisconnectView` on `MVPTemplateView`, login required, `never_cache`. Routes
`account_assistant` (`""`) and `account_assistant_disconnect` (`<int:pk>/disconnect/`), included by
a project at `account/assistant/`. Disconnect revokes every access and refresh token of that
client for the person in one transaction and writes nothing else (FR-015, FR-020). Another person's
connection, or an unknown one, is a 404.

### The Account Center entry (story 1)

`menus.py` appends one `AccountEntry` to `AccountCenterMenu` with `section="integrations"`, named
`assistant_connections`, `pages=("account_assistant_disconnect",)`. No group of its own.

### The tool list (story 6)

`servers.py` finds the project's server with `django_mcpz.oauth.discovery.resolve_mcp_server`
(public) from the reversed path. The listing goes through the server's own `tools/list`
handling: a shallow copy of the server whose public `auth` attribute is replaced by a function
that accepts the request, called with a `POST` request carrying the protocol headers and a
`tools/list` body, with `request.user` set to the signed-in person. The response's JSON gives each
tool's `title`, `description` and `annotations.readOnlyHint`, already filtered by each tool's
permission check. Research R10 records the probe: the server refuses the bare call with 401
because its OAuth check wants a bearer token, and the copy answers 200 listing only the permitted
tools. No private attribute is read and nothing is issued or written.

### How-to-connect (story 5)

`servers.server_details(request)` returns the absolute address and the server's title (falling
back to its name) or nothing when the setting names no URL. The section is a component built from
the prototype's `how_to_connect.html` markup; the copy control is the one the prototype uses.

## Docs

Per `CONSTITUTION.md`'s quality bar, README and CHANGELOG move in this pull request:

- **README**: a section on turning the feature on (the `mcp` extra, the app ahead of
  `django_mcpz.oauth`, the URL include, the setting), the icon names, what "last active" means,
  tool titles and descriptions written for people (story 1, 5, 6), then extending a row, the
  component, the consent page and adding a page to the Integrations section, with examples
  (story 7).
- **CHANGELOG**: an "Unreleased" entry per story as it lands, not left for the release.
- **CONSTITUTION.md**: Articles XII and XIV amended, version and date by its own rules (T006).
- **CONTEXT.md**: AI assistant, connection, consent page; "Integration" reconciled (T006).
- **docs/adr/0008**: the package provides the AI assistant page itself (T006). The number is
  re-checked against `origin/main` before each push.
- **Translation**: every string the templates and Python add is marked (FR-026); the locale files
  are updated when the repository's command for it says so.

## Story order

Foundational, then 1, 2, 3, 4, 5, 6, 7, one at a time in one working tree. `index.html` is copied
whole in story 3; story 1 needs a page to land on, so T004 copies it with the three cards that
belong to later stories removed (the connections card's body, how to connect, what it can do), and
stories 3, 5 and 6 each put their part back exactly as the prototype has it. The file is the
prototype's when story 6 ends.

## Risks

- **Tool list.** Settled in research R10. It needs a shallow copy of the server and a replaced
  `auth`: a server whose `tools/list` handling gains a check beyond `auth` and the permission test
  would answer differently. The test builds a real server with the OAuth check and a permission
  that refuses, so a django-mcpz change that breaks this fails here.
- **Connect instructions (FR-017).** The steps for Claude, ChatGPT and command-line tools are
  checked against each assistant's current menus in story 5 and the check is recorded in
  `decisions.md`. If a menu cannot be checked from here, the step says so in the pull request description.
- **Test database for django-mcpz.** Its models live in the dev group's environment only; the
  settings used for the "without django-mcpz" tests omit the apps.
