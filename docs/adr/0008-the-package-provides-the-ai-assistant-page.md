# ADR 0008 — The package provides the AI assistant page itself

**Status:** accepted

## Decision

django-mcpz keeps clients, authorisation codes and tokens, and this package provides the browser
page for them: an AI assistant page in the Account Center's Integrations section, where a person
sees the assistants they have connected and disconnects any of them. It also draws django-mcpz's
consent, base and error pages on the project's entrance layout.

- The page lives in the `mvp_accounts.integrations.mcp` app, installed with an `mcp` extra, the same
  way the API tokens pages sit behind the `api` extra
  ([ADR 0005](0005-the-package-provides-the-api-tokens-pages.md)). A project that has not added the
  app gets no entry, no page and no import error.
- The package adds no model and no migration. A connection is read from django-mcpz's own tables.
  Disconnecting sets the revocation time on that person's tokens for one assistant and the expiry
  time on their approvals of it that were not yet exchanged, which are the only writes the package
  makes to those tables.
- The package issues no token and checks no request. That stays django-mcpz's.
- "Last active" is when the person's newest token from the assistant was issued, because
  django-mcpz records no use of a token.
- Nothing is asked of django-mcpz upstream. The maintainer ruled that the page is built on what
  django-mcpz already records, and the reading of "last active" above is the honest one that
  allows.

## Why

django-mcpz has no page where a person sees and revokes their own connections. Its admin is for
staff, and a person disconnecting an assistant they no longer use is another way of managing their
own account, reached from the same place as the rest of it. A browser page for a person's account
is outside what django-mcpz sets out to do, as it is for django-rest-knox, so the page is built
here rather than proposed there.

Reading from django-mcpz's tables, rather than keeping a record of connections here, means the page
cannot disagree with what django-mcpz will accept, and there is nothing to migrate.

## Revisit if

django-mcpz adds a page where a person manages their own connections, or records the use of a token,
or this package is asked to issue or check tokens itself, which would be a different decision.
