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
