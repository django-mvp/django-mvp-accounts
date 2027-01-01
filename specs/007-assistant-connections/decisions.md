# Decisions — 007 AI assistant connections

The issue was specified without a round of questions to the maintainer. The prototype on the
`prototype-assistant-connections` branch and the decisions recorded in its `PROTOTYPE.md` were
already agreed with him. Each place where the issue and the prototype were silent is listed here
with the reading chosen.

## The reading the specification is built on

A signed-in person connects their own AI assistant to their account on a project that serves an MCP
server with django-mcpz. They approve it on django-mcpz's consent page, drawn on the project's
entrance layout and identifying how the assistant identified itself. They see their connected
assistants on an AI assistant page in the Account Center's Integrations section, disconnect any of
them through a confirmation page, find out how to connect one, and see what a connected assistant
can do. A developer turns it on with the `mcp` extra, the `mvp_accounts.integrations.mcp` app, one
URL include and the `MVP_ACCOUNTS_MCP_ENDPOINT` setting, and extends the row and the consent page
through templates and slots. No models: django-mcpz's clients and tokens are read and revoked. The
work serves G2 and G3. No roadmap item covers it, and no sibling feature request overlaps it.

## D1 — Seven stories, kept as the prototype lists them

The prototype's "Features" section lists seven stories in build order. Each is a distinct thing a
person sets out to do: approve, see, disconnect, find out how to connect, see what an assistant can
do; and for a developer, turn it on and extend it. Settings, safeguards and variants (the badge's
three kinds, the empty state, the system check, the copy control) are scenarios under them, not
stories. The developer's and the site user's stories stay separate.
**ADR:** none — a plan of stories, local to this feature

## D2 — "Last active" is when the newest token was issued, and nothing is asked upstream

django-mcpz records no use of an OAuth access token. `Client.last_used_at` exists but is per client,
not per person, and is "when a token was last issued to the client". The page shows, per person and
client, when the person's newest token from that client was issued, which is when the assistant last
signed in or refreshed, and the README says so (FR-012, FR-022). Asking django-mcpz to record use
per token was the prototype's other option. Not chosen: the honest reading is enough for a person
deciding whether to keep a connection, and the maintainer has asked that nothing be asked of django-mcpz upstream.
**ADR:** none — a wording of one column, documented in the README

## D3 — The tool list goes through django-mcpz's own tool listing

The prototype read `server._tools`. The requirement is the tools the server lists for this person
(FR-018), read through its own listing. In django-mcpz 1.2.0 the only public way to that listing is
the server view itself, which authenticates with the server's `auth` callable before it handles
`tools/list` and checks the protocol headers. That is possible in-process without a private
attribute (a request built for the signed-in person, a JSON-RPC `tools/list` message, the server's
`auth` and protocol checks satisfied through its public constructor argument and headers), and
planning picks the mechanism. It is reported at the specification gate as a risk rather than ruled
impossible. Nothing is asked of django-mcpz upstream.
**ADR:** none — see D14, one function in the servers module

## D4 — A missing MCP endpoint hides two sections and warns at start-up

The prototype silently dropped the how-to-connect section when the URL name did not resolve. The
spec keeps the page working (list and disconnect need no server) and adds a Django system check
warning (FR-004), as the prototype's "Faked or skipped" list asked of story 5. The tool list on the
AI assistant page is also absent then, since it reads the same server.
**ADR:** none — local to this feature

## D5 — The system check belongs to story 1, the visible effect to story 5

The setting is introduced in story 1, so its check is a story 1 scenario. Story 5 covers what the
person sees when it does not resolve.
**ADR:** none — local to this feature

## D6 — The constitution amendment also names django-mcpz in Article XII

Article XIV is amended as the issue says. Article XII lists the upstream packages that do the work,
so django-mcpz joins that list in the same amendment (FR-003). The version is bumped by the
constitution's own rules: the build decides between MINOR and MAJOR from how much of Article XIV's
meaning changes.
**ADR:** none — recorded in the constitution's own amendment

## D7 — An ADR records that the package provides the AI assistant page

Article XII says a feature upstream does not have is built here only with a record under
`docs/adr/`. django-mcpz has no page where a person sees and revokes their own connections; its
admin is for staff. As with the API tokens pages (ADR 0005), a browser page for a person's account
is outside what django-mcpz sets out to do, so no upstream issue is proposed and FR-024 requires the
record.
**ADR:** docs/adr/0008-the-package-provides-the-ai-assistant-page.md

## D8 — "Integration" in CONTEXT.md is reconciled, not dropped

CONTEXT.md lists "Integration" under terms not used, for django-accounts-center's plugin system.
This feature adds an `integrations/` app path (the maintainer, 2026-12-08) and places its entry in django-mvp's
Integrations section (the maintainer, 2026-12-09). The glossary keeps avoiding the word for a supported
package in prose, and says the app path and the Account Center section are the two places it
appears (FR-023).
**ADR:** none — a glossary edit, recorded in CONTEXT.md

## D9 — The demo keeps its SQLite setting

The prototype set WAL mode and immediate transactions on the demo's database because allauth's
sessions write on every request and concurrent MCP and browser requests locked SQLite. The
prototype asked story 1 to decide. Kept, in the demo only, with its comment. It asks nothing of a
project.
**ADR:** none — the demo only, nothing downstream inherits it

## D10 — The error page leads to the AI assistant page, which needs sign-in

The prototype's error page links to the AI assistant page and falls back to `/` if the URL does not
resolve. django-mcpz's authorize view sends a signed-out person to sign in before it can show the
error, so the page is only ever drawn for a signed-in person, who can reach the AI assistant page.
**ADR:** none — local to this feature

## D11 — The `tools` icon is one of the documented names

PROTOTYPE.md lists five icon names; the prototype's templates and demo settings also draw `tools`
for the "What can my assistant do?" card. FR-021 lists six. `warning` and `copy` are reused from
names the package or django-mvp already document.
**ADR:** none — documented in the README's icon table

## D12 — No roadmap item, and no new goal

No roadmap item covers this feature, and no goal names AI assistants. G2 and G3 cover what it adds
to the package: pages in the host project's look, gated on installation. Whether the roadmap or the
goals should gain an entry for it is left to the next roadmap review.
**ADR:** none — a roadmap note, local to this feature

## D13 — The tools template becomes a component, how-to-connect goes inline

The prototype draws `how_to_connect.html` and `tools.html` with `{% include %}`. The repository's
Django standard (section 6) says a reused piece of template in a Cotton repository is a component,
never an include partial, and the tools list is drawn on two pages. The tools list moves to `cotton/mvp_accounts/assistant/` with its markup unchanged. `how_to_connect.html` has one caller, so it goes inline in `index.html`, so the screens do not change.
`mvp_accounts/assistant/connection.html` stays an included template because FR-019 makes it the
file a project overrides and extends, which a component cannot be.
**ADR:** none — local to this feature, nothing downstream inherits it.

## D14 — The tool list calls a copy of the server with its `auth` replaced

django-mcpz 1.2.0 lists tools only inside the server's view, after its `auth` check, and the
OAuth check wants a bearer token a signed-in page does not have. The listing therefore goes
through a shallow copy of the server whose public `auth` attribute accepts the request, called
with a `tools/list` request for the signed-in person (research R10). The permission test on each
tool still runs against that person. The copy's `auth` replaces the server's only when the
server's own `auth` is django-mcpz's `oauth_auth` or `public`, the cases where the token a consent
issues would pass that check anyway. For any other `auth` nothing is listed, because the consent
page names its server from a request parameter and would otherwise show tool names the server's own
check refuses. No token is issued or written and no private attribute is
read, so the maintainer's ruling that nothing is asked of django-mcpz upstream holds.
**ADR:** none — local to this feature, one function in `servers.py`.

## D15 — Disconnect also expires approvals that were not exchanged

An authorization code that was approved but not yet exchanged is not a token, and could be
exchanged until it expired (minutes). Disconnect now expires the person's unexchanged codes for the
client in the same transaction as the revocation, so "its next request will be refused" holds. The
revocation also locks the person's live refresh tokens for the client first, so a refresh that
commits at the same moment waits and then finds its token revoked. FR-015 and FR-020 allow both
writes.
**ADR:** none — a change inside this feature.

## D16 — Design review, one round

Eleven findings (one high, five medium, five low). Applied as plan and task edits: the listing
request carries the real request's host and scheme and a failing listing shows no list; behaviour
sits on classes; the shared mapping holds colour, icon and data-source value only; README and
CHANGELOG move into the stories that add each name; tests mirror the source tree; how-to-connect
stays inline; the copy control's source is named; tests added and dropped. The unexchanged-code
window is closed in D15. Editorial notes are swept into plan and tasks.
**ADR:** none — a review log.

## D17 — The test project's settings change to install the new apps

`tests/settings.py` is a pre-existing test module. It changes only to install django-mcpz and its
OAuth app (T001); no assertion changes. The demo's own settings take the app in T005, and the test
settings drop it there so it is installed once.
**ADR:** none — local to this feature.

## D18 — The connect instructions were checked against current documentation

Checked on 2026-12-09 against Anthropic's custom connectors page for Claude
(support.claude.com, "Get started with custom connectors using remote MCP"), the Claude Code
documentation for MCP servers (code.claude.com/docs/en/mcp), and OpenAI's pages on connecting
custom MCP servers in ChatGPT (help.openai.com article 12584461 and developers.openai.com, custom
MCP server guide). All three differed from the prototype's words, so the copy changed and the
layout did not:

- Claude: the path is Customize › Connectors, then + Add, then Add custom connector, then
  Continue and a sign-in method. A Team or Enterprise owner adds it first.
- ChatGPT: apps and connectors are now plugins. The flow is Plugins, the plus button, Add custom
  MCP server, then a risk tick box, Create as a plugin, and installing it.
- Command line: `claude mcp add` only registers the server. Signing in is `claude mcp login`.

The ChatGPT menu label should be confirmed in a live account before a release (FR-017).
**ADR:** none — documentation wording.
