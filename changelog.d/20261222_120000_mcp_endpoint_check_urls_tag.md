### Changed

- The system check for `MVP_ACCOUNTS_MCP_ENDPOINT` is registered under Django's `urls` tag, so `python manage.py check --tag urls` now includes it. It still runs in a plain `python manage.py check`.
