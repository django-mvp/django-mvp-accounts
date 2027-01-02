# Feature Specification: AI assistant connections

**Feature Branch**: `007-assistant-connections`

**Created**: 2026-12-09

**Status**: Draft

**Serves**: G2, the consent page and the AI assistant page look like part of the host project: the
consent page on its entrance layout, the AI assistant page in its Account Center. G3, all of it
appears only in a project that installs the `mcp` extra and adds the app, and adopting it takes an
extra, an app, one URL include and, at most, one setting.

**Roadmap**: none. No roadmap item covers a person connecting their own AI assistant.

**Issue**: #103

**Depends on**: #102, delivered, the update to django-mvp 0.48.0, which gives the Account Center its
`integrations` section.

**Input**: A person connects their own AI assistant (Claude, ChatGPT, a command-line agent) to their
account on a project's site, sees which assistants are connected, and disconnects any of them. A
project that serves an MCP server with django-mcpz turns this on through an optional `mcp` extra
and a `mvp_accounts.integrations.mcp` app. A project that does not gets nothing from it.

## What this package provides, and what it does not

django-mcpz is the authorization server. It registers clients, draws a consent page, issues,
refreshes and checks tokens, and decides which tools a request may use. This feature adds none of
that. It provides:

- django-mcpz's consent, base and error pages drawn on the host project's entrance layout, the way
  the package already draws allauth's pages;
- an AI assistant page in the Account Center's Integrations section, listing the assistants a
  person has connected, with a confirmed Disconnect for each, how to connect one, and what a
  connected assistant can do;
- one setting, `MVP_ACCOUNTS_MCP_ENDPOINT`, the URL name of the project's MCP endpoint;
- an optional `mcp` install extra, so django-mcpz arrives at versions the package is tested
  against.

It adds no model and no migration. A connection is read from django-mcpz's own clients, codes and
tokens, and disconnecting sets the revocation time on that person's tokens for one client, which is
the only write the feature makes to django-mcpz's tables. It issues no token and checks no request.
It offers no choice between reading and changing: django-mcpz stores a scope but never checks it,
so such a choice would need a view in front of django-mcpz's authorize step and a check in every
tool. A project that wants one adds it through the consent page's extension point (story 7).

The constitution's Article XIV says today that the package does not issue tokens to third-party
applications. That stays true: django-mcpz issues them. The article is amended to say this package
may draw the consent page and list and revoke a person's connections for a project that has chosen
django-mcpz (FR-003).

## Clarifications

### Session 2026-12-09

- Q: What is one connection, one per approval or one per assistant? → A: One per client. A person
  who approves the same client twice has one connection, and disconnecting it revokes the tokens
  from both approvals.
- Q: Which approvals count as a connection? → A: A client counts when the person holds an access
  token from it that is unrevoked and unexpired, or a refresh token that is unrevoked, unused and
  unexpired. An approval whose code was never exchanged, and one whose tokens were all revoked or
  have expired, is not listed.
- Q: What does "last active" mean, when django-mcpz records no use of an OAuth token? → A: When
  this person's most recent token from this client was issued, which is when the assistant last
  signed in or refreshed. The page and the documentation present it as that. Nothing is asked of
  django-mcpz upstream for it.
- Q: How are "Connected" and "Active" shown? → A: "Connected" shows the date and time the
  assistant connected, in the project's date and time format. "Active" shows Django's own
  time-since display, as it renders, weeks and months included. The package adds no time filter
  of its own.
- Q: Where does a client's name come from, and how is that shown? → A: From what django-mcpz
  records: a client identified by the address of a metadata document is published by that
  document's host; a client that registered itself and only returns to the person's own computer
  is a local agent; any other client registered itself and returns to another website, and its
  name is only what it gave. Anyone who owns a domain can publish a document naming itself
  anything, so no kind is shown as vouched for: a published name is stated as a fact about who
  published it, in a neutral colour. Each connection and the consent page show which of the three
  it is and the host involved, from one shared source of truth, so the two pages never disagree.
- Q: Which tools are listed as what an assistant can do? → A: The tools the MCP server's own
  tool listing returns for the signed-in person, with each one's title and description and whether
  it only reads. On the consent page they are the tools of the server being authorized; on the AI
  assistant page they are the tools of the server `MVP_ACCOUNTS_MCP_ENDPOINT` names. They are read
  through django-mcpz's own tool listing, never through its private attributes.
- Q: What happens when `MVP_ACCOUNTS_MCP_ENDPOINT` names no URL? → A: The AI assistant page still
  lists and disconnects connections, without the how-to-connect section or the tool list, and a
  Django system check warns the developer at start-up.
- Q: Does the error page lead anywhere? → A: Yes, to the AI assistant page, which a signed-in
  person can reach. django-mcpz only shows the error page to a signed-in person.
- Q: Does the demo's database setting (WAL mode, immediate transactions) stay? → A: Yes, in the
  demo only. The demo serves browser pages and MCP requests together on SQLite, and without it
  concurrent requests lock the database. It is not something the package asks of a project.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A developer adds assistant connections to a project (Priority: P1)

A developer whose project serves an MCP server with django-mcpz and its OAuth app wants the people
using the site to connect their own assistants to it. They install this package with its `mcp`
extra, add `mvp_accounts.integrations.mcp` to `INSTALLED_APPS` ahead of `django_mcpz.oauth`,
include the package's assistant URLs, and, if their MCP endpoint's URL name is not `mcp`, set
`MVP_ACCOUNTS_MCP_ENDPOINT` to it. They map the icon names the pages draw to their icon pack. The
consent page now looks like their site, and the Account Center has an AI assistant entry in its
Integrations section. A developer whose project does not serve an MCP server does none of this,
and their project is unchanged.

**Why this priority**: Nothing else in the feature exists until a project can turn it on, and a
project that has not turned it on must be left alone (G3, Article XIII).

**Independent Test**: In the demo, which has the app installed and an MCP server routed as `mcp`,
open the Account Center signed in and check the AI assistant entry is in the Integrations section
and leads to the AI assistant page. In a project without django-mcpz, check the package imports,
the Account Center renders and nothing about assistants appears.

**Acceptance Scenarios**:

1. **Given** a project with the app installed and its URLs included, **When** a signed-in person
   opens the Account Center, **Then** it has an AI assistant entry in the Integrations section
   that leads to the AI assistant page.
2. **Given** a project without django-mcpz installed, **When** the project starts and the Account
   Center renders, **Then** nothing raises and no assistant entry appears.
3. **Given** a project with django-mcpz installed and this package's app not installed, **When**
   django-mcpz's consent page renders, **Then** it is django-mcpz's own page, unchanged.
4. **Given** the app is installed ahead of `django_mcpz.oauth`, **When** django-mcpz renders its
   consent or error page, **Then** the page is drawn on the project's entrance layout.
5. **Given** a project whose MCP endpoint is routed under a URL name other than `mcp`, **When** the
   developer sets `MVP_ACCOUNTS_MCP_ENDPOINT` to that name, **Then** the AI assistant page finds
   that server for its address and its tools.
6. **Given** `MVP_ACCOUNTS_MCP_ENDPOINT` names a URL that does not exist, **When** the project
   runs its system checks, **Then** a warning names the setting and the missing URL name.
7. **Given** someone who is not signed in, **When** they request the AI assistant page or a
   disconnect page, **Then** they are sent to sign in and see no connections.
8. **Given** a person on any page of a project whose Account Center has other entries in its
   Integrations section, **When** the Account Center renders, **Then** the AI assistant entry
   shares that section with them and is marked current on the AI assistant page and its disconnect
   page.

---

### User Story 2 - A person approves an assistant on the consent page (Priority: P1)

A signed-in person has added the site to their assistant, and the assistant sends them to the
site to ask for access. The consent page, drawn like the site's sign-in pages, names the assistant
and the site it wants to reach, and shows how the assistant identified itself: published by its
own website, a local agent running on their computer, or an assistant that named itself and
returns to another website. Every assistant that is not a local agent comes with a warning to
allow access only if they started the request. It names the website the assistant is connected
through, shows the scope it asks for when it sends one, says who they are signed in as with a way
to sign out if that is the wrong account, and lets them allow or refuse. If the assistant's request is one the site cannot accept, they see the
site's error page instead.

**Why this priority**: Approving is how every connection starts. A consent page that does not
identify the assistant lets a look-alike take access (MCP security guidance, confused deputy;
RFC 7591 section 5).

**Independent Test**: In the demo, after the seed command, open the consent links it prints for a
published client, a self-registered client and a local client, and check each page identifies the
client as that kind with the right host. Open the authorize address with an unknown client ID and
check the error page appears on the entrance layout and leads to the AI assistant page.

**Acceptance Scenarios**:

1. **Given** a client identified by the address of a metadata document, **When** the consent page
   renders, **Then** it marks the client as published, in a neutral colour and with no icon of
   approval, says its name is published by the host that serves the document, and warns the person
   to allow access only if they started the request and recognise that host.
2. **Given** a client that registered itself and returns only to localhost, **When** the consent
   page renders, **Then** it marks the client as a local agent and says it runs on the person's
   computer.
3. **Given** a client that registered itself and returns to another website, **When** the consent
   page renders, **Then** it marks the client's name as unconfirmed, names the website it is
   connected through, and warns the person to allow access only if they started the request.
   A local agent comes with no warning.
4. **Given** any consent page, **When** it renders, **Then** it names the client and the MCP
   server being authorized, the website the client is connected through (or that it runs on the
   person's computer), and the person who is signed in.
5. **Given** the person allows, **When** the form is submitted, **Then** django-mcpz completes the
   authorization as it does without this package. **Given** they refuse, **Then** django-mcpz
   refuses it.
6. **Given** an authorize request django-mcpz rejects before redirecting (an unknown client, a
   redirect address the client did not register), **When** the person is shown the error, **Then**
   it is drawn on the entrance layout, keeps django-mcpz's error code and description available to
   anyone who asks for them, and leads to the AI assistant page.
7. **Given** a person who is not signed in, **When** an assistant sends them to the consent page,
   **Then** django-mcpz sends them to sign in first, and they return to the consent page.
8. **Given** an assistant that asks for a scope, **When** the consent page renders, **Then** the
   page shows the scope it asked for, and shows none when it asked for none.
9. **Given** a person signed in as the wrong account, **When** they choose to sign out on the
   consent page, **Then** they are signed out and sent back to the same consent request, which
   asks them to sign in.

---

### User Story 3 - A person sees the assistants connected to their account (Priority: P1)

A signed-in person wants to check what can reach their account. They open the AI assistant page in
the Account Center's Integrations section and see one row for each assistant connected: its name,
how it identified itself with the host involved, when it connected and when it was last active.
Pressing the identification explains what it means. With nothing connected, the page says so and
explains what connecting an assistant would allow.

**Why this priority**: A person cannot decide what to disconnect until they can see what is
connected, and the list is the only place they can.

**Independent Test**: In the demo, sign in as regular.user@example.com after the seed command and
check the page lists exactly four connections: the published Claude, the self-registered Claude
returning to claude-connect.app, ChatGPT and Claude Code returning to localhost. The approval whose
code was never exchanged and the one whose tokens were revoked are absent. Press each row's
identification and check it explains itself. Sign in as regular.user2@example.com and check the
empty state.

**Acceptance Scenarios**:

1. **Given** a person with connections, **When** they open the AI assistant page, **Then** each
   connected client is listed once, newest connection first, with its name, how it identified
   itself, when it connected and when it was last active.
2. **Given** an approval whose code was never exchanged for a token, **When** the page renders,
   **Then** that client is not listed.
3. **Given** a client whose tokens for this person are all revoked or expired, **When** the page
   renders, **Then** it is not listed.
4. **Given** a client whose access token has expired but whose refresh token is unused, unrevoked
   and unexpired, **When** the page renders, **Then** it is listed.
5. **Given** a person who approved the same client twice, **When** the page renders, **Then** that
   client is one row.
6. **Given** two people who each have connections, **When** one opens the page, **Then** only
   their own connections are listed.
7. **Given** a connection's identification, **When** the person presses it, **Then** an
   explanation opens that says what that kind of identification means for deciding whether to
   keep it, and names the host involved.
8. **Given** a connection, **When** the row renders, **Then** "connected" is when its first
   approval was completed and "last active" is when this person's most recent token from that
   client was issued, with "connected" shown as a date and time and "last active" with Django's own time-since
   display.
9. **Given** a client that gave no name, **When** its row renders, **Then** it is named by the
   website it returns to.
10. **Given** a person with no connections, **When** they open the page, **Then** it shows an empty
    state and the rest of the page (how to connect, what an assistant can do) still renders.
11. **Given** the same client, **When** it appears on the consent page and as a row, **Then** both
    identify it as the same kind with the same host.

---

### User Story 4 - A person disconnects an assistant (Priority: P1)

A person sees an assistant they no longer use, or do not recognise. They choose Disconnect on its
row and land on a confirmation page that warns them the assistant loses access everywhere at once,
shows the connection, and offers Cancel or Disconnect. They confirm. The assistant is gone from the
list, they are told it is disconnected, and its next request to the MCP server is refused. Their
other connections keep working.

**Why this priority**: Cutting off one assistant without touching the others is what makes it safe
to connect one in the first place.

**Independent Test**: In the demo, sign in as regular.user@example.com, disconnect the
self-registered Claude returning to claude-connect.app, confirm, and check it has left the list
while the other three remain. Check every access and refresh token that client held for this
person is revoked, and that a request to the MCP server with its access token is refused.

**Acceptance Scenarios**:

1. **Given** a connection, **When** the person chooses Disconnect on its row, **Then** a
   confirmation page shows that connection, without its actions, and a warning that it loses
   access at once.
2. **Given** the confirmation page, **When** the person confirms, **Then** every access and refresh
   token that client holds for that person is revoked, the person returns to the AI assistant
   page, the connection is no longer listed, and they are told it was disconnected.
3. **Given** the confirmation page, **When** the person cancels, **Then** nothing is revoked and
   they return to the AI assistant page.
4. **Given** a connection made through two approvals, **When** it is disconnected, **Then** the
   tokens from both are revoked.
5. **Given** another person's connection, or a client the person has no connection to, **When**
   they request its disconnect page or post to it, **Then** they get a not-found response and
   nothing is revoked.
6. **Given** a disconnected client, **When** it presents its revoked access token to the MCP
   server, **Then** django-mcpz refuses it, and its revoked refresh token cannot get a new one.
7. **Given** a person who disconnects one client, **When** the page reloads, **Then** their other
   connections and the tokens behind them are untouched, and no other person's tokens for the same
   client are touched.

---

### User Story 5 - A person finds out how to connect an assistant (Priority: P2)

A person wants to connect their assistant and does not know how. On the AI assistant page they find
three steps, the site's MCP server address with a button that copies it, and short instructions for
Claude, ChatGPT and command-line tools. They follow them, approve on the consent page, and ask the
assistant to list its tools to confirm it is connected.

**Why this priority**: Without it a person must already know the server's address and their
assistant's menus. Useful, but a connection made another way works the same.

**Independent Test**: In the demo, open the AI assistant page, check the address shown is the
absolute address of the demo's MCP endpoint, copy it with the button, and check the instructions
for each assistant are present. Set `MVP_ACCOUNTS_MCP_ENDPOINT` to a name with no URL and check
the section is absent and the system check warns.

**Acceptance Scenarios**:

1. **Given** `MVP_ACCOUNTS_MCP_ENDPOINT` resolves, **When** the AI assistant page renders, **Then**
   it shows the server's absolute address, a control that copies it, the steps to connect, and
   instructions for Claude, ChatGPT and command-line tools.
2. **Given** the server has a title, **When** the section renders, **Then** it names the server by
   that title. **Given** it has none, **Then** it falls back to the server's name.
3. **Given** `MVP_ACCOUNTS_MCP_ENDPOINT` names no URL, **When** the page renders, **Then** the
   section is absent and the rest of the page renders.
4. **Given** the instructions for command-line tools, **When** they render, **Then** they include a
   command that adds the server's address.
5. **Given** a person using a keyboard or a screen reader, **When** they use the copy control,
   **Then** it can be reached and pressed from the keyboard and its result is announced.

---

### User Story 6 - A person sees what a connected assistant can do (Priority: P2)

A person deciding whether to allow an assistant, or whether to keep one connected, wants to know
what it can do with their account. On the consent page they open a list of what the assistant will
be able to do; on the AI assistant page they find the same list. Each entry names one tool,
describes it, and says whether it only reads or makes changes. The list holds only the tools this
person is allowed to use, as the server would list them to the assistant.

**Why this priority**: It turns "allow access" into an informed choice. The connection works
without it.

**Independent Test**: In the demo, whose server has one tool that reads and one that changes, open
the AI assistant page and a consent page and check both list the two tools with the right marking.
Give a tool a permission the person lacks and check it disappears from both lists.

**Acceptance Scenarios**:

1. **Given** a server with tools this person may use, **When** the AI assistant page renders,
   **Then** it lists each of them with its title, its description, and whether it only reads or
   makes changes.
2. **Given** a consent page, **When** it renders, **Then** it lists the tools of the server being
   authorized that this person may use, the same way.
3. **Given** a tool whose permission check refuses this person, **When** either list renders,
   **Then** the tool is absent from it, as it is absent from the server's own tool listing for
   them.
4. **Given** a tool marked as only reading, **When** listed, **Then** it is shown as only reading.
   **Given** any other tool, **Then** it is shown as making changes.
5. **Given** a tool with no title, **When** listed, **Then** it is named from its tool name.
6. **Given** a server with no tool this person may use, or no server found, **When** either page
   renders, **Then** the list is absent and the page renders.
7. **Given** the list is built, **When** the tools are read, **Then** they come from django-mcpz's
   own tool listing, and nothing reads a private attribute of its server.

---

### User Story 7 - A developer extends a connection row or the consent page (Priority: P3)

A developer's project gives assistants something extra, a read-only mode, or a count of what the
assistant has done. They override `mvp_accounts/assistant/connection.html`, extend it, and fill its
blocks to add badges, details, actions or anything else to every row. They use the
`<c-mvp_accounts.assistant.connection>` component's slots directly where they draw a connection
elsewhere. On the consent page, they fill the `consent.access` block inside the form to add their
own fields, which their own code then handles. They add their own assistant pages to the Account
Center's Integrations section. The README shows each with an example.

**Why this priority**: The feature is whole without it. It is how a project adds what this package
deliberately leaves out.

**Independent Test**: In a test project, override the row template to fill each block and the
consent template to fill `consent.access`, and check the content appears in the right place on
the AI assistant page, the disconnect page row (without actions) and the consent page, inside its
form.

**Acceptance Scenarios**:

1. **Given** a project that overrides `mvp_accounts/assistant/connection.html` and extends it,
   **When** it fills `connection.badges`, `connection.details`, `connection.actions` or
   `connection.extra`, **Then** that content appears on every row of the AI assistant page in the
   matching place, and Disconnect is still there.
2. **Given** the connection component, **When** a developer passes its `badges`, `details` or
   `actions` slots or its default slot, **Then** the content appears in the matching place.
   **Given** `plain`, **Then** the row is drawn without actions.
3. **Given** a project that extends the consent template and fills `consent.access`, **When** the
   consent page renders, **Then** that content is inside the consent form and is submitted with
   the person's decision.
4. **Given** a project that adds its own entry to the Account Center's Integrations section,
   **When** the Account Center renders, **Then** it sits in the same section as the AI assistant
   entry.
5. **Given** the README, **When** a developer follows its examples for the row, the component, the
   consent page and an extra Account Center entry, **Then** each works as written.

---

### Edge Cases

Each was checked against the code it depends on: django-mcpz 1.2.0's `oauth.views`,
`oauth.models` and `server`, and django-mvp 0.48.0's `AccountCenterMenu`. See `research.md`,
"Assumptions checked".

- **A client with redirect addresses on localhost and on another host** is not a local agent. It is
  local only when every address it was approved with is on localhost; the hosts it returns to are
  all named.
- **A client returning to `127.0.0.1` or `::1`** is a local agent like one returning to
  `localhost`. The set of local hosts is django-mcpz's own, not a copy.
- **A published client's host** is the host of its client ID address, which is where django-mcpz
  fetched its metadata document from.
- **An authorize request with a valid client but a bad scope or resource** is redirected back to
  the client by django-mcpz with an error, not shown on the error page. This package does not change
  that.
- **The consent page reached signed out**: django-mcpz sends the person to sign in before it loads
  the client, so the error and consent pages are only ever drawn for a signed-in person.
- **A refresh after Disconnect**: the client's refresh tokens are revoked with its access tokens, so
  it cannot come back without a new approval.
- **A new approval after Disconnect**: the same client appears again as a new connection, with a new
  connected time.
- **Two tabs disconnect the same connection**: the second finds no connection and gets not-found;
  nothing fails.
- **A person who is made inactive**: django-mcpz already refuses their tokens. Their connections
  list is not reachable because they cannot sign in.
- **A server whose tool permission check needs a user**: the tool list is read for the signed-in
  person, so permission checks that read `request.user` see them.
- **django-mvp's Account Center with no Integrations section entries of its own**: the AI assistant
  entry is the section's only entry and the section is drawn with it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The package MUST offer django-mcpz as an optional install extra named `mcp`, bounded
  to the major version CI runs against, and MUST NOT depend on it otherwise. The package MUST
  import, its other pages render and its Account Center build in a project without django-mcpz.
- **FR-002**: Everything in this feature MUST live in the `mvp_accounts.integrations.mcp` app, and
  MUST take effect only in a project that adds that app to `INSTALLED_APPS` and includes its URLs.
  The app MUST be documented as going ahead of `django_mcpz.oauth`.
- **FR-003**: `CONSTITUTION.md` MUST be amended so Article XIV allows drawing django-mcpz's consent
  pages and listing and revoking a person's connections, while still stating that this package
  issues no tokens to third-party applications, and Article XII MUST name django-mcpz as the
  upstream for it. The version and Last Amended date MUST be updated by the constitution's own
  rules.
- **FR-004**: A setting `MVP_ACCOUNTS_MCP_ENDPOINT` MUST name the URL of the project's MCP endpoint,
  defaulting to `"mcp"`. A Django system check MUST warn when the app is installed and the setting
  names no URL, when the URL it names is not an MCP server, and when `django_mcpz.oauth` comes
  before this app in `INSTALLED_APPS`.
- **FR-005**: django-mcpz's `authorize`, `base` and `error` templates MUST be drawn on the host
  project's entrance layout, without changing what django-mcpz's views pass to them or do with
  the submitted decision.
- **FR-006**: The consent page MUST name the client, the MCP server being authorized, the website
  the client is connected through or that it runs on the person's computer, the scope the client
  asked for when it sent one, and the signed-in person, and MUST let the person allow or refuse. It
  MUST let the person sign out, which returns them to the same consent request.
- **FR-007**: Every client MUST be placed in exactly one of three kinds: published (identified by
  the address of a metadata document), local agent (registered itself, every redirect address on a
  host django-mcpz counts as local), or self-registered (any other). The kind and its host MUST
  come from one definition that the consent page and the connection row both read, together with
  what each kind displays, and both draw the kind's badge from one component. A published client
  MUST be shown in a neutral colour with no icon of approval, as a name published by its host,
  and MUST NOT be described as confirmed.
- **FR-008**: Every client on the consent page that is not a local agent MUST come with a warning
  to allow access only if the person started the request, worded for its kind. A self-registered
  client MUST also be marked as having an unconfirmed name.
- **FR-009**: The error page MUST keep django-mcpz's error code and description available to the
  person on request, and MUST lead to the AI assistant page.
- **FR-010**: The AI assistant page MUST be reachable only by a signed-in person, and its entry
  MUST be appended to the Account Center's `integrations` section and be current on the AI
  assistant page and its disconnect pages.
- **FR-011**: A connection MUST be one client for which the person holds an access token that is
  unrevoked and unexpired, or a refresh token that is unrevoked, unused and unexpired, whether or
  not the authorization code the token came from still exists. The page MUST list each such client
  once, newest first, and nothing else.
- **FR-012**: Each connection MUST show its name, its kind and host with an explanation the person
  can open, when it connected and when it was last active. "Connected" is when the earliest approval
  still behind one of its live tokens was completed, or the earliest live token was issued when no
  approval remains; "last active" is when this person's most recent token from that client was
  issued. "Connected" MUST show that date and time, and "last active" MUST use Django's own
  time-since display. Each is in a `<time>` element whose `datetime` holds the full moment. A client with no name MUST be named by
  the website it returns to.
- **FR-013**: Each connection MUST be drawn by the component `<c-mvp_accounts.assistant.connection>`,
  built on django-mvp's list row, with `badges`, `details` and `actions` slots, a default slot,
  and a `plain` option that draws it without actions.
- **FR-014**: With no connections, the page MUST show an empty state.
- **FR-015**: Disconnect MUST go through a confirmation page that shows the connection without its
  actions. Confirming MUST revoke, in one transaction, every access and refresh token the client
  holds for that person, and expire the person's authorization codes for that client that have not
  been exchanged, and nothing else. A refresh that is under way when the person confirms MUST NOT
  leave a working token behind. A connection that is not the person's MUST give
  not-found.
- **FR-016**: When the MCP endpoint resolves, the AI assistant page MUST show its absolute address
  with a control that copies it, three steps to connect, and instructions for Claude, ChatGPT and
  command-line tools. When it does not, the section MUST be absent.
- **FR-017**: The instructions for each assistant MUST be checked against that assistant's current
  menus before the feature ships, and the check recorded.
- **FR-018**: The AI assistant page and the consent page MUST list the tools the relevant MCP server
  lists for the signed-in person, each with its title (or a name derived from the tool's name),
  its description, and whether it only reads or makes changes. The list MUST be read through
  django-mcpz's own tool listing and MUST NOT read a private attribute of its server. A server
  whose own access check is neither django-mcpz's OAuth check nor public MUST list no tools on
  either page, so the pages never show what that check would refuse.
- **FR-019**: `mvp_accounts/assistant/connection.html` MUST draw each row and offer the blocks
  `connection.badges`, `connection.details`, `connection.actions` and `connection.extra`. The
  consent template MUST offer a `consent.access` block inside its form.
- **FR-020**: The package MUST add no model and no migration, and MUST write nothing to
  django-mcpz's tables except, on Disconnect, the revocation time of a person's tokens and the
  expiry time of their authorization codes that were not exchanged.
- **FR-021**: The icon names the pages draw (`assistant`, `plug`, `tools`,
  `local-agent`, `disconnect`, alongside the existing ones they reuse) MUST be documented for
  projects to map, and the demo MUST map them.
- **FR-022**: The README MUST cover turning the feature on, the setting, the icon names, what
  "last active" means, that tool titles and descriptions are shown to people and should be written
  for them, and, with examples, extending a row, the component, the consent page and adding a
  project's own page to the Integrations section. The CHANGELOG MUST record the additions.
- **FR-023**: `CONTEXT.md` MUST define the terms this feature adds (AI assistant, connection,
  consent page) and reconcile its entry on "Integration" with the `integrations` app path and
  django-mvp's Integrations section.
- **FR-024**: A record under `docs/adr/` MUST state that the package provides the AI assistant page
  itself, because django-mcpz has no page where a person sees and revokes their connections.
- **FR-025**: The demo MUST install django-mcpz with an MCP server that has one tool that reads and
  one that changes, routed as `mcp`, with django-mcpz's OAuth URLs, and a seed command that creates
  the connections the stories' independent tests name.
- **FR-026**: Every string the feature adds MUST be marked for translation.

### Traceability

| Story | Requirements |
|---|---|
| US1 developer adds assistant connections | FR-001, FR-002, FR-003, FR-004, FR-010, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026 |
| US2 person approves on the consent page | FR-005, FR-006, FR-007, FR-008, FR-009, FR-026 |
| US3 person sees connected assistants | FR-007, FR-010, FR-011, FR-012, FR-013, FR-014, FR-026 |
| US4 person disconnects | FR-013, FR-015, FR-020, FR-026 |
| US5 person finds how to connect | FR-004, FR-016, FR-017, FR-026 |
| US6 person sees what an assistant can do | FR-018, FR-022, FR-026 |
| US7 developer extends a row or the consent page | FR-013, FR-019, FR-022 |

### Key Entities

- **AI assistant**: an application a person uses (Claude, ChatGPT, a command-line agent) that
  reaches the host project's MCP server as them. To django-mcpz it is a client.
- **Connection**: one AI assistant that currently has access to one person's account: a client for
  which the person holds a live access token or a usable refresh token. Read from django-mcpz's
  records, never stored by this package.
- **Consent page**: django-mcpz's page where a signed-in person allows or refuses an assistant's
  request for access, drawn here on the entrance layout.
- **Kind of client**: published, local agent, or self-registered, from what django-mcpz records
  about how the client identified itself and where it returns to.
- **Tool**: one action the MCP server offers an assistant, with a title, a description and a
  marking of whether it only reads.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer following the README alone can turn the feature on in a project that
  already serves an MCP server with django-mcpz, with no change to django-mcpz's URLs or settings.
- **SC-002**: A project without django-mcpz starts, renders the Account Center and shows nothing
  about assistants.
- **SC-003**: For every published, local and self-registered client, the consent page and the
  connection row identify the same kind with the same host.
- **SC-004**: A person sees every assistant connected to their account, once each, and nothing that
  is not a connection or belongs to someone else.
- **SC-005**: After a person disconnects an assistant, its next request with any token it held for
  them is refused, and every other connection still works.
- **SC-006**: The tools a person sees listed on either page are exactly those the MCP server lists
  to an assistant connected as them.

## Assumptions

- django-mcpz 1.2 is the version range tested; its authorize view's context (`client`,
  `redirect_host`, `redirect_is_local`, `resource`, `server_title`, `user`) and its error view's
  (`error`, `description`) are what the templates use.
- A project that wants a choice of access (read-only, say) builds it itself through the
  `consent.access` block and its own checks; this package offers none.

## Boundary

- **Not in this feature**: a log of what an assistant has done, with undo (the maintainer, 2026-12-08: a
  project that needs one builds it and adds its page to the Integrations section); a choice between
  reading and changing; per-call "last used" times, which django-mcpz does not record; any page
  neither the prototype nor `main` has.
- **Removing the demo's `"dock"` renderer** is a separate fix (#104).
- **Organisations** (#70) are unrelated; this feature lists a person's own connections only.
