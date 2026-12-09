"""The account side of an MCP server served with django-mcpz.

A project that lets people connect their own AI assistant installs the ``mcp``
extra and adds ``mvp_accounts.integrations.mcp`` to ``INSTALLED_APPS`` ahead of
``django_mcpz.oauth``. It then gets django-mcpz's consent and error pages in the
site's own look, and an AI assistant page in the Account Center listing what is
connected.

Nothing here stores anything, and nothing goes beyond what django-mcpz does:
connections are read from its own clients and tokens.
"""
