# Tasks — 007 AI assistant connections

**Branch**: `007-assistant-connections` · **Plan**: [plan.md](plan.md) · **Research**: [research.md](research.md) · **Spec**: [spec.md](spec.md)

Every task follows the red-green-refactor cycle of Article I. A task is done when its tests pass,
the tree is green, and the work is committed. Documentation for a public name lands in the task
that introduces it.

The templates under `mvp_accounts/integrations/mcp/templates/` are copied from the branch
`origin/prototype-assistant-connections` with `git show origin/prototype-assistant-connections:<path>`
and cleaned. A task changes one only where it says so, and never its markup order or its words. Reflowing a line longer than djlint's limit is formatting, not redrawing.
No name in any file starts with an underscore. Lines are at most 88 characters. No test asserts
wording, a CSS class, an icon or a width. Rows are found by `data-` attributes the templates carry,
forms by field name, messages by level, links by `href`.

## Order

**Foundational → US1 → US2 → US3 → US4 → US5 → US6 → US7, one at a time, in one working tree**
(plan, *Story order*).

---

## Phase 1: Foundational

- [ ] T001 The `mcp` extra and the test project's apps
- [ ] T002 Factories for django-mcpz's client, code and tokens

### T001 — The `mcp` extra and the test project's apps

**Files**: `pyproject.toml`, `uv.lock`, `tests/settings.py`, `tests/urls.py`,
`tests/test_integrations/__init__.py`, `tests/test_integrations/test_mcp/__init__.py`, `tests/test_integrations/test_mcp/test_install.py`

Research R1, R9. `mcp = ["django-mcpz>=1.2,<2"]` under optional dependencies, and the same
requirement in the dev group. The test settings install `django_mcpz`, `django_mcpz.oauth` and
`mvp_accounts.integrations.mcp` (the app itself arrives in T003: this task adds only the two
django-mcpz apps) and the test URLs include django-mcpz's OAuth routes. The template-subject test modules are added to the repository's non-mirror paths. Tests: the two apps load,
`makemigrations --check` is clean.

### T002 — Factories for django-mcpz's client, code and tokens

**Files**: `tests/factories.py`, `tests/conftest.py`

Research R2. `ClientFactory`, with the published and the registered client written as two conftest fixtures that call it with overrides, `AuthorizationCodeFactory`, `AccessTokenFactory` and `RefreshTokenFactory`
for a user from the existing user factory, with `expires_at`, `revoked_at`, `used_at` and
`created_at` overridable. `created_at` is set with an update after creation if the field is
automatic. Tokens are stored by digest: the factory keeps the plain value on the instance so a test
can send it.

---

## Phase 2: User Story 1 — A developer adds assistant connections to a project (P1)

Issue: #107. Delivers FR-001 to FR-004, FR-010, FR-020 to FR-026 as their parts fall here.

- [ ] T003 [US1] The app, the setting and the system check
- [ ] T004 [US1] The AI assistant page, its route and its Account Center entry
- [ ] T005 [US1] The demo's MCP server, settings, routes and seed command
- [ ] T006 [US1] The constitution, CONTEXT.md, the ADR, README, CHANGELOG and icon names

### T003 — The app, the setting and the system check

**Files**: `mvp_accounts/integrations/__init__.py`, `mvp_accounts/integrations/mcp/__init__.py`,
`apps.py`, `servers.py`, `checks.py`, `tests/settings_without_mcp.py`,
`tests/test_integrations/test_mcp/test_servers.py`, `tests/test_integrations/test_mcp/test_checks.py`,
`tests/test_without_mcp.py`

Plan *Setting and check*, research R3. `servers.ConfiguredServer.endpoint_name()` reads
`MVP_ACCOUNTS_MCP_ENDPOINT`, default `"mcp"`. The check warns, naming the setting and the missing
URL name, when the app is installed and the name does not reverse, when the name is not an MCP
server, and when the OAuth app is listed first. `settings_without_mcp` omits all
three apps: tests assert the package imports, the Account Center renders and no assistant entry
appears (acceptance 2, SC-002), that an Account Center without the app's URLs included still renders (an assertion on what the menu does when `view_name` does not reverse), and that with django-mcpz installed and this app not, django-mcpz's
own consent template renders (acceptance 3).

### T004 — The AI assistant page, its route and its Account Center entry

**Files**: `mvp_accounts/integrations/mcp/urls.py`, `views.py`, `menus.py`,
`templates/mvp_accounts/assistant/index.html`, `tests/urls.py`,
`tests/test_integrations/test_mcp/test_views.py`, `tests/test_integrations/test_mcp/test_menu.py`

Plan *Views*, *The Account Center entry*, *Story order*. `AssistantView` for a signed-in person, a
redirect to sign in for anyone else (acceptance 7). `index.html` is the prototype's with the connections card's body removed and the how-to-connect and tools cards removed whole. The entry is appended to the `integrations` section with
`AccountCenterMenu.append(entry, section="integrations")`, current on this page and on the
disconnect route's name (acceptance 1, 8, FR-010). The prototype's comment in `menus.py` and
`index.html` that points at an Assistant group is rewritten to name the Integrations section.
Tests: the entry is in the section; it is marked current here.

### T005 — The demo's MCP server, settings, routes and seed command

**Files**: `demo/assistant.py`, `demo/settings.py`, `demo/urls.py`,
`demo/management/commands/seed_assistant_connections.py`, `tests/test_demo.py`

FR-025, research R4, spec clarification on the database. The demo installs django-mcpz, its OAuth
app and `mvp_accounts.integrations.mcp` ahead of `django_mcpz.oauth`, routes the server as `mcp` at
`/mcp` with django-mcpz's OAuth URLs, and includes the assistant URLs at `account/assistant/`
ahead of django-mvp's routes. The server has one tool that reads and one that changes. The seed
command follows the prototype's `seed_assistant_prototype`: regular.user@example.com with four
connections, regular.user2@example.com with none, two hidden approvals, and the printed consent
links. The demo's SQLite settings (WAL mode, immediate transactions) stay in the demo. Tests: the
command is idempotent and creates the four listed connections and the two that are not.

### T006 — The constitution, CONTEXT.md, the ADR, README, CHANGELOG and icon names

**Files**: `CONSTITUTION.md`, `CONTEXT.md`, `docs/adr/0008-the-package-provides-the-ai-assistant-page.md`,
`README.md`, `CHANGELOG.md`, `demo/settings.py`, `tests/test_integrations/test_mcp/test_docs.py`

FR-003, FR-021 to FR-024, decisions D6 to D8, D11. Article XIV allows the consent page and
listing and revoking connections and still states that this package issues no token; Article XII
names django-mcpz as the upstream; version and date follow the constitution's own rules.
CONTEXT.md defines AI assistant, connection and consent page and reconciles "Integration". The ADR follows `docs/adr/` as the other records do, quoting the maintainer's ruling that nothing is asked of django-mcpz upstream in place of the upstream link. README: turning it on (the request context processor is needed), the setting, the icon
names (`assistant`, `plug`, `tools`, `published`, `local-agent`, `disconnect`), what "last active"
means. CHANGELOG: Unreleased entries for the extra, the app and the setting. The demo maps the six
icon names. Tests: each icon name the templates draw is mapped in the demo's settings (read from
the template sources, so a new name fails here).

---

## Phase 3: User Story 2 — A person approves an assistant on the consent page (P1)

Issue: #108. Delivers FR-005 to FR-009.

- [ ] T007 [US2] The kinds of client and what each displays
- [ ] T008 [US2] The consent, base and error pages on the entrance layout

### T007 — The kinds of client and what each displays

**Files**: `mvp_accounts/integrations/mcp/clients.py`,
`mvp_accounts/integrations/mcp/templatetags/__init__.py`,
`mvp_accounts/integrations/mcp/templatetags/mvp_accounts_assistant.py`,
`tests/test_integrations/test_mcp/test_clients.py`, `tests/test_integrations/test_mcp/test_templatetags.py`

Plan *Kinds of client*, research R5. `ClientKind` with published, local agent and self-registered;
`client_kind(client, redirect_hosts)`; one mapping from each kind to its colour name, icon name and `data-source` value (the templates keep their own words). `LOCAL_HOSTS` is django-mcpz's. A client is local only when every
redirect host it was approved with is a local host (edge case). `publisher(client)` returns the
host of a published client's ID. A filter `client_kind` and a filter `publisher` expose them to
templates. `views.redirect_label()` of the prototype is not carried across. Tests cover the three
kinds, a client with both a local and a remote address, `127.0.0.1` and `::1`.

### T008 — The consent, base and error pages on the entrance layout

**Files**: `mvp_accounts/integrations/mcp/templates/django_mcpz/oauth/base.html`,
`authorize.html`, `error.html`, `README.md`, `CHANGELOG.md`, `tests/test_integrations/test_mcp/test_consent_pages.py`

The look, rows 1 to 3. `authorize.html` reads the mapping through the filter of T007 in place of
its two copies of the badge's three branches, keeps `c-badge`, and keeps the `consent.access`
block inside the form. The error page keeps django-mcpz's error code and description available
and links to the AI assistant page (D10). Tests through the real django-mcpz authorize view for a
signed-in person: each kind renders its kind and host; the form posts allow and deny to
django-mcpz's own handling; the error page renders for an unknown client with status 400 and has
a link whose `href` is the AI assistant page; a signed-out request is sent to sign in first;
the warning is present for a self-registered client and absent for the others (found by a `data-` attribute); `error.html` renders the code and description it was given (acceptance 1 to 7).

---

## Phase 4: User Story 3 — A person sees the assistants connected to their account (P1)

Issue: #109. Delivers FR-011 to FR-014.

- [ ] T009 [US3] The connections a person has
- [ ] T010 [US3] The connection row and the AI assistant page with connections

### T009 — The connections a person has

**Files**: `mvp_accounts/integrations/mcp/connections.py`, `tests/test_integrations/test_mcp/test_connections.py`

Plan *Connections*, research R6, R7. `Connection` and `connections_for(user)`, `connection_for(user,
client_pk)`. Tests for acceptance 1 to 6, 8, 9: never-exchanged codes, revoked and expired tokens,
an expired access token with a live refresh token, one client approved twice, another person's
connections, `connected_at` and `last_active_at`, a client with no name named by its host. The
`name`, `is_local`, `kind` and `publisher` properties read the mapping of T007.

### T010 — The connection row and the AI assistant page with connections

**Files**: `mvp_accounts/integrations/mcp/templates/cotton/mvp_accounts/assistant/connection.html`,
`templates/mvp_accounts/assistant/connection.html`, `templates/mvp_accounts/assistant/index.html`,
`views.py`, `README.md`, `CHANGELOG.md`, `tests/test_integrations/test_mcp/test_views.py`, `tests/test_components/`

The look, rows 4 to 6. The row's Disconnect link reverses a route that T012 adds, with `{% url ... as %}`, so it is empty until then. The component draws a `c-mvp.list.row` with slots `badges`, `details`,
`actions`, the default slot and `plain`. The two filters of the prototype that turned a moment
into "n days ago" are not carried across: "Active" is `{{ moment|timesince }}` with `ago` text from the translation as the prototype words it, and "Connected" is the date and time, `{{ moment|date:"DATETIME_FORMAT" }}`. `index.html` gets its connections
card and its empty state back, exactly as the prototype has them. `AssistantView` passes
`connections` (acceptance 1, 10, 11). Tests: the demo's four rows by `data-` attribute, the empty
state, the rest of the page rendering with none, the badge explanation present on each row, the
component's slots and `plain`.

---

## Phase 5: User Story 4 — A person disconnects an assistant (P1)

Issue: #110. Delivers FR-015.

- [ ] T011 [US4] Disconnecting a connection
- [ ] T012 [US4] The confirmation page

### T011 — Disconnecting a connection

**Files**: `mvp_accounts/integrations/mcp/connections.py`, `tests/test_integrations/test_mcp/test_connections.py`

`disconnect(user, client)` revokes, in one transaction, every unrevoked access and refresh token
that client holds for that person, and writes nothing else. Tests: both tokens of two approvals,
another client's tokens untouched, another person's tokens for the same client untouched, a token
already revoked keeps its first time, the revoked access token is refused by django-mcpz's own
authentication and the revoked refresh token is refused (acceptance 4, 6, 7).

### T012 — The confirmation page

**Files**: `mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/disconnect.html`,
`views.py`, `urls.py`, `CHANGELOG.md`, `tests/test_integrations/test_mcp/test_views.py`

The look, row 7. `DisconnectView`: GET shows the confirmation with the connection drawn `plain`,
POST revokes, adds a success message and returns to the page. Cancel returns without revoking.
Another person's connection or an unknown pk is a 404 on both methods. Tests: acceptance 1 to 3, 5, the entry is current on the disconnect page, and a signed-out GET redirects to sign in.

---

## Phase 6: User Story 5 — A person finds out how to connect an assistant (P2)

Issue: #111. Delivers FR-004 (the visible half), FR-016, FR-017.

- [ ] T013 [US5] The server's address and title
- [ ] T014 [US5] The how-to-connect section

### T013 — The server's address and title

**Files**: `mvp_accounts/integrations/mcp/servers.py`, `views.py`,
`tests/test_integrations/test_mcp/test_servers.py`

`server_details(request)` returns the absolute address and the title (the server's `title`, or its
`name`), or nothing when the setting names no URL. `AssistantView` passes both. Tests: acceptance
2 and 3, and a different URL name set through the setting (acceptance 5 of story 1).

### T014 — The how-to-connect section

**Files**:
`mvp_accounts/integrations/mcp/templates/mvp_accounts/assistant/index.html`, `README.md`, `CHANGELOG.md`, `decisions.md`,
`tests/test_integrations/test_mcp/test_views.py`

The look, row 8: the markup goes inline in `index.html`, unchanged (plan, *Where the look moves*). The
instructions for Claude, ChatGPT and command-line tools are checked against each assistant's
current documentation and the check is recorded in `decisions.md` with the date and the pages read
(FR-017). Tests: the section is present with the address and a copy control reachable by its
`data-` attribute and by keyboard order, absent when no URL resolves, the command-line
instructions include a command that adds the address (acceptance 1 to 5). README gains the part
of the section about what the page shows.

---

## Phase 7: User Story 6 — A person sees what a connected assistant can do (P2)

Issue: #112. Delivers FR-018.

- [ ] T015 [US6] Listing the tools through the server's own tool listing
- [ ] T016 [US6] The tools on the AI assistant page and the consent page

### T015 — Listing the tools through the server's own tool listing

**Files**: `mvp_accounts/integrations/mcp/servers.py`, `tests/test_integrations/test_mcp/test_servers.py`

Plan *The tool list*, research R10. `tools_for(request, path)` returns, for the signed-in person,
a list of `{title, description, changes}` from the server's `tools/list` answer, in order. A tool
with no title is named from its tool name. The request copies the signed-in request's host and scheme. A server that cannot be found, or a listing that raises (logged), gives an empty list. Tests with a real `MCPServer` that has an icon and is protected by django-mcpz's OAuth check, run under `ALLOWED_HOSTS` that leaves out `testserver`: the listing is the permitted tools only, a tool whose permission refuses this person
is absent, `readOnlyHint` becomes `changes=False`, any other tool `changes=True`, a permission that reads `request.mcp_token` leaves the consent page rendering without the list, and no module of the app accesses an attribute starting with an underscore (a test over the package's source). Nothing is written to
django-mcpz's tables and no token is created (assert row counts before and after).

### T016 — The tools on the AI assistant page and the consent page

**Files**: `mvp_accounts/integrations/mcp/templatetags/mvp_accounts_assistant.py`,
`templates/cotton/mvp_accounts/assistant/tools.html`,
`templates/mvp_accounts/assistant/index.html`, `templates/django_mcpz/oauth/authorize.html`,
`README.md`, `CHANGELOG.md`, `tests/test_integrations/test_mcp/test_templatetags.py`, `tests/test_integrations/test_mcp/test_views.py`,
`tests/test_integrations/test_mcp/test_consent_pages.py`

The look, row 9, moved to a component, markup unchanged. The `assistant_tools` tag takes the
consent page's `resource` or none, and calls `tools_for`. `index.html` and `authorize.html` get
their tools part back exactly as the prototype has it. Tests: both pages list both demo tools with
the right marking, a tool the person lacks permission for is absent from both, no tools or no
server renders the page without the list (acceptance 1 to 6). README: tool titles and
descriptions are shown to people and are written for them.

---

## Phase 8: User Story 7 — A developer extends a connection row or the consent page (P3)

Issue: #113. Delivers FR-019, FR-022.

- [ ] T017 [US7] The extension points work as documented
- [ ] T018 [US7] README examples

### T017 — The extension points work as documented

**Files**: `tests/test_integrations/test_mcp/test_extending.py`, `tests/templates_mcp_override/`

Tests in a test project that overrides `mvp_accounts/assistant/connection.html` and the consent
template: content filled into `connection.badges`, `connection.details`, `connection.actions` and
`connection.extra` appears in the right place on every row and Disconnect stays; the component's
slots and `plain` draw as documented; content in `consent.access` is inside the form and is
submitted with the decision; a project's own entry appended to the `integrations` section sits with
the AI assistant entry (acceptance 1 to 4). Source changes only if a block turns out to be missing.

### T018 — README examples

**Files**: `README.md`, `CHANGELOG.md`, `tests/test_integrations/test_mcp/test_docs.py`

README and CHANGELOG lines for the consent page's `consent.access` block (T008), the row component's slots and `plain` and the `connection.html` blocks (T010) and Disconnect (T012) are written in those tasks. T018 keeps the four worked examples (extend a row, use the component, extend the consent page, add a page to the
Integrations section), each written as the test of T017 runs it. A test reads the README's example
blocks and checks each template block name and each tag it uses exists (acceptance 5).
