### Added

- `manage.py check` warns when `MVP_ACCOUNTS_MCP_ENDPOINT` names a URL that is not an MCP server (`mvp_accounts_mcp.W002`), and when `django_mcpz.oauth` comes before `mvp_accounts.integrations.mcp` in `INSTALLED_APPS` (`mvp_accounts_mcp.W003`). The existing warning for a name that does not reverse reads "No URL is named 'mcp' (MVP_ACCOUNTS_MCP_ENDPOINT, default 'mcp')".

### Changed

- The URL name of the endpoint is read by `ConfiguredServer.endpoint_name()` instead of the function `servers.endpoint_name()`.
