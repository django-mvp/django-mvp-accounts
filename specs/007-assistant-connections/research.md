# Research — 007 AI assistant connections

Written at specification time. Planning adds to it.

## Assumptions checked

Each was checked on 2026-12-09 against `main` at 7814df1 with its locked dependencies, and against
django-mcpz 1.2.0 as the prototype installs it.

- **The Account Center has an `integrations` section.** django-mvp 0.48.0's `mvp.menus` defines
  `AccountCenterMenu` sections including `("integrations", "Integrations")`, and `append(entry,
  section=...)` places an entry at the end of a named section. Holds.
- **The entrance layout can host django-mcpz's pages.** `mvp_accounts/entrance/base.html` extends
  `entrance/layout.html`, which offers the `heading` and `content` blocks the prototype's
  `django_mcpz/oauth/base.html` fills. Holds.
- **django-mcpz's template names and context.** `django_mcpz/oauth/{base,authorize,error}.html`
  ship in django-mcpz 1.2.0. The authorize view passes `user`, `client`, `redirect_uri`,
  `redirect_host`, `redirect_is_local`, `resource`, `server_title`, `server_icon`,
  `server_icon_dark` and `scope`. The error view passes `error` and `description` with status 400.
  The view submits on `decision == "allow"`. Holds.
- **Sign-in before the consent and error pages.** The authorize view redirects an anonymous person
  to sign in before it loads the client. Holds.
- **Local hosts are django-mcpz's.** `django_mcpz.oauth.conf.LOCAL_HOSTS` is
  `{"localhost", "127.0.0.1", "::1"}`, and the authorize view uses it for `redirect_is_local`.
  Holds; the build imports it.
- **Client kinds.** `Client.Kind` is `registered` or `metadata`. Holds.
- **No per-token record of use.** Access and refresh tokens have `revoked_at` and `expires_at`;
  refresh tokens have `used_at` (exchanged). `Client.last_used_at` is per client: "when a token was
  last issued to the client". Holds; see `decisions.md`, D2.
- **Revoked tokens are refused.** `oauth_auth` refuses a token that is not `is_valid` and a user
  who is not active. Holds.
- **Tool listing.** `MCPServer` keeps tools in the private `_tools` and lists them only through
  `__call__` → `_tools_list`, filtered by each tool's `permitted(request)`. There is no public
  listing method. Reaching it means calling the server view; see `planning-notes.md`.
- **Not in `main` yet.** django-mcpz is not in `main`'s `pyproject.toml` or lock. The `mcp` extra
  adds it.

## Planning research (2026-12-09)

Each entry answers a question the plan needs; the planning notes are answered at the end.

- **R1 The extra.** `mcp = ["django-mcpz>=1.2,<2"]` as an optional dependency, and the same in the
  dev group so the suite and the demo run on it. Nothing else changes in `[project] dependencies`.
- **R2 Factories.** django-mcpz's token models store a digest of the value; a factory that keeps the
  plain value on the instance lets a test send a real bearer token to the server.
- **R3 The setting and the check.** A URL name read with `getattr(settings, ...)`, checked by
  `reverse`. django-mcpz offers no setting for this and nothing to reuse.
- **R4 Demo.** The prototype's `demo/assistant.py`, settings and routes are the record of what the
  demo needs; `django_mcpz.oauth.discovery.resolve_mcp_server(path)` is public and finds the server
  for a path.
- **R5 Kinds.** `Client.kind` is `metadata` or `registered`; `LOCAL_HOSTS` is
  `django_mcpz.oauth.conf.LOCAL_HOSTS` and is imported.
- **R6 Live tokens.** An access token counts when `revoked_at` is null and `expires_at` is in the
  future; a refresh token when `revoked_at` and `used_at` are null and `expires_at` is in the future.
  A code with neither is never a connection.
- **R7 Time since.** "Active" uses Django's `timesince` filter, as it renders; "Connected" is the
  `date` filter with `DATETIME_FORMAT`. The package adds no filter.
- **R8 What already exists.** See *What already exists* below.
- **R9 Test settings.** `tests/settings.py` gains the two django-mcpz apps; a second settings file
  omits all three apps to prove the package works without them, as the repository does for allauth,
  knox, mfa, socialaccount and usersessions.
- **R10 The tool list.** Probed on 2026-12-09 against django-mcpz 1.2.0 with an `MCPServer` whose
  `auth` is `oauth_auth` and whose two tools are one that reads and one whose permission refuses:
  a `POST` to the server's `tools/list` with a signed-in session and no bearer token is answered
  401 (the server's check wants a token, and the feature must not mint one). A shallow copy of the
  same server with its public `auth` attribute replaced by a function that returns `None`
  answers 200 and lists only the permitted tool, with `title`, `description` and
  `annotations.readOnlyHint`. The copy shares the original's tools and changes nothing on it. The
  call needs the `MCP-Protocol-Version` and `Mcp-Method` headers and the two `_meta` fields in
  the body that the server requires of any client. The built request must copy the real request's host and scheme, or an icon's address fails `ALLOWED_HOSTS` with 400. Nothing private is read.

### Planning notes answered

- **The prototype**: adopted as the agreed design; *The look* in the plan names each file.
- **Setting name**: adopted, `MVP_ACCOUNTS_MCP_ENDPOINT`.
- **No time filter of its own**: adopted, R7.
- **Dock renderer**: already gone from `main` (pull request 105).
- **Tool list without `server._tools`**: adopted, R10.
- **Shared pieces**: adopted. One mapping for the kind of client (T007), one row component
  (T010, reused in T012), one tools component (T016).
- **Duplication to remove**: adopted. `LOCAL_HOSTS` is imported, `redirect_label()` is dropped, the
  badge's branches are written once.
- **Menu placement**: adopted, `AccountCenterMenu.append(entry, section="integrations")`.

## What already exists

| New piece | Searched | Found |
|---|---|---|
| Time since, date | Django | `timesince` and `date` filters. No new filter. |
| Local host list | installed package | `django_mcpz.oauth.conf.LOCAL_HOSTS`. Imported. |
| Finding the server from a path | installed package | `django_mcpz.oauth.discovery.resolve_mcp_server`. Used. |
| Listing the tools | installed package | the server's own `tools/list` handling. Used through its view. |
| Revoking a token | installed package | `revoked_at` on the token rows. One update, no new method. |
| Account Center entry | django-mvp | `AccountCenterMenu.append(..., section=...)`. Used. |
| The list row, avatar, badge, steps, collapse, dropdown, copy control | django-mvp and daisy-cotton | components. Used. |
| Connections list, kinds of client, views | none | new code, small. |
