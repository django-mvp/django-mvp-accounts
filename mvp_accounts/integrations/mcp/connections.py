"""A person's connected assistants, read from django-mcpz's own tables.

A connection is a client holding a token of the person's that is live or can
still be refreshed, found from the tokens themselves. An approval whose code
was never exchanged has no token, so it is never a connection.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

from django.db import transaction
from django.utils import timezone
from django_mcpz.oauth.models import (
    AccessToken,
    AuthorizationCode,
    Client,
    RefreshToken,
)

from mvp_accounts.integrations.mcp.clients import ClientKind

__all__ = ["Connection"]


@dataclass
class Connection:
    """One assistant that currently has access to one person's account.

    Attributes:
        client: The OAuth client.
        user: The person who connected it.
        connected_at: When the earliest approval still behind a live token was
            completed, else when the earliest live token was issued.
        last_active_at: When the person's newest token from the client was issued.
        redirect_hosts: Each host the person was sent back to, once each.
    """

    client: Client
    user: Any
    connected_at: datetime
    last_active_at: datetime
    redirect_hosts: list[str] = field(default_factory=list)

    @property
    def pk(self) -> int:
        """The client's primary key, which identifies the connection."""
        return self.client.pk

    @property
    def name(self) -> str:
        """The client's name, or the host it returns to when it gave none."""
        if self.client.name:
            return self.client.name
        return self.redirect_hosts[0] if self.redirect_hosts else self.client.client_id

    @property
    def kind(self) -> ClientKind:
        """Where the assistant's name comes from."""
        return ClientKind.of(self.client, self.redirect_hosts)

    @property
    def is_local(self) -> bool:
        """Whether the assistant runs on the computer the person connected from."""
        return self.kind is ClientKind.LOCAL

    @property
    def publisher(self) -> str:
        """The host a published client's ID is served from, else ``""``."""
        return ClientKind.publisher(self.client)

    @classmethod
    def for_user(cls, user) -> list["Connection"]:
        """Return the person's connections, newest first.

        Connections are found from the tokens, so one stays listed when
        something else has deleted the authorization code it came from.

        Args:
            user: The signed-in person.

        Returns:
            One connection for each client that holds an unrevoked, unexpired
            access token or an unrevoked, unused, unexpired refresh token of
            the person's.
        """
        now = timezone.now()
        access = list(
            AccessToken.objects.filter(
                user=user, revoked_at__isnull=True, expires_at__gt=now
            ).select_related("client", "code")
        )
        refresh = list(
            RefreshToken.objects.filter(
                user=user,
                revoked_at__isnull=True,
                used_at__isnull=True,
                expires_at__gt=now,
            ).select_related("client", "code")
        )
        by_client: dict[int, dict[str, list]] = {}
        for kind, group in (("access", access), ("refresh", refresh)):
            for token in group:
                held = by_client.setdefault(
                    token.client_id, {"access": [], "refresh": []}
                )
                held[kind].append(token)
        connections = []
        for held in by_client.values():
            tokens = [*held["access"], *held["refresh"]]
            codes = {t.code_id: t.code for t in tokens if t.code is not None}
            approvals = sorted(codes.values(), key=lambda code: code.created_at)
            connected = (
                approvals[0].used_at or approvals[0].created_at
                if approvals
                else min(t.created_at for t in tokens)
            )
            hosts: list[str] = []
            for code in approvals:
                host = urlsplit(code.redirect_uri).hostname or ""
                if host not in hosts:
                    hosts.append(host)
            connections.append(
                cls(
                    client=tokens[0].client,
                    user=user,
                    connected_at=connected,
                    last_active_at=max(t.created_at for t in held["access"] or tokens),
                    redirect_hosts=hosts,
                )
            )
        return sorted(connections, key=lambda c: c.connected_at, reverse=True)

    @classmethod
    def get(cls, user, pk) -> "Connection | None":
        """Return the person's connection to the client with key ``pk``, if any."""
        return next((c for c in cls.for_user(user) if c.pk == int(pk)), None)

    def disconnect(self) -> None:
        """Revoke every live token this client holds for the person.

        The person's live refresh tokens for the client are locked first, so a
        refresh that is under way waits and then finds its token revoked rather
        than minting an access token the revocation has already passed over. An
        approval the assistant has not yet exchanged is expired first, and the
        exchange locks its code row, so one under way finishes before the
        revocation reads its tokens and a later one is refused. A token that
        was already revoked keeps its first time. Nothing else is written.
        """
        now = timezone.now()
        held = {"user": self.user, "client": self.client}
        with transaction.atomic():
            list(
                AuthorizationCode.objects.select_for_update().filter(
                    used_at__isnull=True, expires_at__gt=now, **held
                )
            )
            AuthorizationCode.objects.filter(
                used_at__isnull=True, expires_at__gt=now, **held
            ).update(expires_at=now)
            list(
                RefreshToken.objects.select_for_update().filter(
                    revoked_at__isnull=True, **held
                )
            )
            for model in (AccessToken, RefreshToken):
                model.objects.filter(revoked_at__isnull=True, **held).update(
                    revoked_at=now
                )
