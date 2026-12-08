"""Seed the AI assistant prototype: connections for regular.user, none for regular.user2.

regular.user has four connections, two of them named "Claude", told apart by
where they return to, plus two approvals that are no connection: one whose code
was never exchanged and one whose tokens were all revoked. regular.user2 has
nothing. Also prints consent-page links for a published, a self-registered and a
local client, and one that fails.
"""

import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django_mcpz.oauth.models import AccessToken, AuthorizationCode, Client, RefreshToken

PASSWORD = "password"
BASE = "http://devserver:8022"

CLIENTS = {
    "claude": dict(client_id="https://claude.ai/oauth/mcp-oauth-client-metadata", kind=Client.Kind.METADATA,
                   name="Claude", redirect_uris=["https://claude.ai/api/mcp/auth_callback"]),
    "chatgpt": dict(client_id="demo-chatgpt", kind=Client.Kind.REGISTERED, name="ChatGPT",
                    redirect_uris=["https://chatgpt.com/connector_platform_oauth_redirect"]),
    "lookalike": dict(client_id="demo-lookalike", kind=Client.Kind.REGISTERED, name="Claude",
                      redirect_uris=["https://claude-connect.app/oauth/callback"]),
    "claude_code": dict(client_id="demo-claude-code", kind=Client.Kind.REGISTERED, name="Claude Code",
                        redirect_uris=["http://localhost:53682/callback"]),
    "cursor": dict(client_id="demo-cursor", kind=Client.Kind.REGISTERED, name="Cursor",
                   redirect_uris=["cursor://anysphere.cursor-mcp/oauth/callback"]),
    "perplexity": dict(client_id="demo-perplexity", kind=Client.Kind.REGISTERED, name="Perplexity",
                       redirect_uris=["https://www.perplexity.ai/rest/connections/oauth_callback"]),
}


def digest() -> str:
    return hashlib.sha256(secrets.token_bytes(32)).hexdigest()


class Command(BaseCommand):
    help = "Seed the AI assistant prototype's connections and accounts."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Refusing to seed with DEBUG off.")
        User = get_user_model()
        users = {}
        for email in ("regular.user@example.com", "regular.user2@example.com"):
            user, _ = User.objects.get_or_create(**{User.USERNAME_FIELD: email}, defaults={"email": email})
            user.set_password(PASSWORD)
            user.save()
            EmailAddress.objects.update_or_create(user=user, email=email, defaults={"verified": True, "primary": True})
            users[email] = user
        regular = users["regular.user@example.com"]
        empty = users["regular.user2@example.com"]
        for user in users.values():
            AuthorizationCode.objects.filter(user=user).delete()
            AccessToken.objects.filter(user=user).delete()
            RefreshToken.objects.filter(user=user).delete()

        now = timezone.now()
        clients = {}
        for key, fields in CLIENTS.items():
            clients[key], _ = Client.objects.update_or_create(
                client_id=fields["client_id"],
                defaults={**{k: v for k, v in fields.items() if k != "client_id"},
                          "fetched_at": now if fields["kind"] == Client.Kind.METADATA else None},
            )

        def connect(client, scope, connected_ago, active_ago, used=True, revoked=False):
            code = AuthorizationCode.objects.create(
                digest=digest(), client=client, user=regular, redirect_uri=client.redirect_uris[0],
                code_challenge="x" * 43, resource=f"{BASE}/mcp", scope=scope,
                expires_at=now - connected_ago + timedelta(minutes=10),
                used_at=(now - connected_ago) if used else None,
            )
            AuthorizationCode.objects.filter(pk=code.pk).update(created_at=now - connected_ago)
            if not used:
                AuthorizationCode.objects.filter(pk=code.pk).update(expires_at=now + timedelta(minutes=5))
                return
            access = AccessToken.objects.create(
                digest=digest(), client=client, user=regular, code=code, resource=f"{BASE}/mcp", scope=scope,
                expires_at=now - active_ago + timedelta(hours=1),
                revoked_at=now - timedelta(days=1) if revoked else None,
            )
            AccessToken.objects.filter(pk=access.pk).update(created_at=now - active_ago)
            refresh = RefreshToken.objects.create(
                digest=digest(), client=client, user=regular, code=code, resource=f"{BASE}/mcp", scope=scope,
                expires_at=now - active_ago + timedelta(days=30), access_token=access,
                revoked_at=now - timedelta(days=1) if revoked else None,
            )
            RefreshToken.objects.filter(pk=refresh.pk).update(created_at=now - active_ago)

        connect(clients["claude"], "read write", timedelta(days=23, hours=3), timedelta(hours=2))
        connect(clients["chatgpt"], "read", timedelta(days=5, hours=6), timedelta(days=2))
        connect(clients["lookalike"], "read", timedelta(hours=20), timedelta(hours=19))
        connect(clients["claude_code"], "read write", timedelta(days=60), timedelta(minutes=12))
        connect(clients["cursor"], "read", timedelta(days=40), timedelta(days=35), revoked=True)
        connect(clients["perplexity"], "read", timedelta(minutes=3), timedelta(minutes=3), used=False)

        self.stdout.write(f"regular.user@example.com: 4 connections. regular.user2@example.com: none. Password: {PASSWORD}")
        for label, key in [("published", "claude"), ("registered itself", "lookalike"), ("local app", "claude_code")]:
            self.stdout.write(f"consent ({label}): {consent_url(clients[key])}")
        self.stdout.write(f"consent (error): {BASE}/oauth/authorize?client_id=unknown-client&response_type=code")


def consent_url(client) -> str:
    return f"{BASE}/oauth/authorize?" + urlencode({
        "client_id": client.client_id, "redirect_uri": client.redirect_uris[0], "response_type": "code",
        "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", "code_challenge_method": "S256",
        "resource": f"{BASE}/mcp", "state": "prototype", "scope": "read write",
    })
