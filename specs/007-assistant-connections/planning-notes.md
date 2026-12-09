# Planning notes — 007 AI assistant connections

Notes for whoever plans this feature. Each one is answered by name in the research and the plan,
as adopted or not adopted with the reason.

## The prototype

This feature is specified from a working prototype. Branch `prototype-assistant-connections`, record
`PROTOTYPE.md` at its root. This feature is the whole of that file's "Features" section: seven
stories, in build order. Its screens, its "Decisions" section and the prototype issue (#98) are
agreed. Run it with `python manage.py seed_assistant_prototype` (regular.user@example.com and
regular.user2@example.com, password `password`).

## The maintainer's rulings at the split (2026-12-09)

- The setting is `MVP_ACCOUNTS_MCP_ENDPOINT`, the URL name of the project's MCP endpoint, `"mcp"` by
  default. The prototype's code still calls it `MVP_ACCOUNTS_ASSISTANT["server_url_name"]`.
- No time-since filter of the package's own: "Active" and "Connected" use Django's own time-since
  display as it renders, weeks and months included.
- Removing the demo's `"dock"` renderer is not part of this feature. It is #104, a separate fix.
- The tool list (story 6) is read through django-mcpz's own `tools/list` handling, never its private
  `server._tools`. If that is impossible, say so; nothing is asked of django-mcpz upstream.
- The django-mvp 0.48.0 update is already on main (#102): the Account Center's `integrations`
  section exists.

## Shared pieces

- **Where a client's name comes from.** `client_source()` plus one mapping of words, colour and
  icon, built in story 2, reused in story 3. The prototype's `connections.client_source()` and
  `Connection.source` feed both the row component
  (`cotton/mvp_accounts/assistant/connection.html`, the dropdown) and the consent page
  (`django_mcpz/oauth/authorize.html`, the badge). Keep `c-badge` in the templates. Each source's
  words, colour and icon go in one mapping beside `client_source()`, so the two templates read the
  same values.
- **The connection row.** The component `<c-mvp_accounts.assistant.connection>` on
  `c-mvp.list.row`, built in story 3, reused in story 4: on the AI assistant page through
  `mvp_accounts/assistant/connection.html`, and on the disconnect page with `plain`.
- **The list of tools.** The `assistant_tools` tag and `tools.html`, built in story 6, used on the
  AI assistant page and the consent page.
- The prototype's "Time since, in one unit" piece is dropped: Django's own time-since display
  replaces its `ago` filter.

## Duplication to remove (from PROTOTYPE.md)

- `connections.LOCAL_HOSTS` repeats django-mcpz's `oauth.conf.LOCAL_HOSTS`. Import theirs.
- `views.redirect_label()` is unused. Drop it.
- The badge's three branches are written twice. The shared mapping above removes that.

## The look is ported, not redrawn

Every file below lands in `main` at the same path and is cleaned to the repo's standards. The plan
names each file, and the design review fails a plan that redraws a screen the prototype already has.
No stylesheet or script of its own: everything uses classes the packaged stylesheet already emits.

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

Screens to compare side by side, each at 390 and 1280 pixels wide, after the seed command:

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

## Menu placement differs from the prototype

The prototype adds an "Assistant" group because it ran on django-mvp 0.46. The build appends the AI
assistant entry to the `integrations` section with
`AccountCenterMenu.append(entry, section="integrations")`, no group of its own. The prototype's
`menus.py` docstring and `index.html` comment that point projects at the Assistant group are
rewritten to point at the Integrations section.

## Reading the tool list without `server._tools`

django-mcpz 1.2.0 handles `tools/list` inside `MCPServer.__call__`, after `self.auth(request)` and
its protocol-version and `_meta` checks (`server.py`, `_tools_list` and `_validate_metadata`). There
is no public method that returns the list. Research decides how to reach that handling for the
signed-in person without a private attribute, and whether a project's own `auth` callable (an OAuth
token check) stands in the way. If no sound way exists, the build reports it before story 6 is built.
