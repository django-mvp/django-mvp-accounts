### Fixed

- The consent page no longer lists the tools of a server that is not behind django-mcpz's OAuth check. A signed-in person could name any MCP server on the site in the authorize request's `resource` parameter and read the title and description of each tool the tool's own permission allowed, even when the server's `auth` refused them. Only a server whose `auth` is `oauth_auth` or `public` is listed, on the consent page and on the AI assistant page, and any other lists nothing. A token for such a server was never accepted, so this exposed names and descriptions only.

### Changed

- The tools card on the AI assistant page names the server the tools belong to.
