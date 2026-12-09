"""A person's connected assistants, read from django-mcpz's own tables.

A connection is a client holding a token of the person's that is live or can
still be refreshed. An approval whose code was never exchanged has no token, so
it is never a connection.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

from django.db import transaction
from django.db.models import Max, Q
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
        connected_at: When the person's first approval of the client was completed.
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

        Args:
            user: The signed-in person.

        Returns:
            One connection for each client that holds an unrevoked, unexpired
            access token or an unrevoked, unused, unexpired refresh token of
            the person's.
        """
        now = timezone.now()
        access = AccessToken.objects.filter(
            user=user, revoked_at__isnull=True, expires_at__gt=now
        )
        refresh = RefreshToken.objects.filter(
            user=user, revoked_at__isnull=True, used_at__isnull=True, expires_at__gt=now
        )
        codes = (
            AuthorizationCode.objects.filter(user=user)
            .filter(Q(accesstoken__in=access) | Q(refreshtoken__in=refresh))
            .select_related("client")
            .distinct()
            .order_by("created_at")
        )
        by_client: dict[int, Connection] = {}
        for code in codes:
            host = urlsplit(code.redirect_uri).hostname or ""
            connection = by_client.get(code.client_id)
            if connection is None:
                connected = code.used_at or code.created_at
                by_client[code.client_id] = cls(
                    client=code.client,
                    user=user,
                    connected_at=connected,
                    last_active_at=connected,
                    redirect_hosts=[host],
                )
            elif host not in connection.redirect_hosts:
                connection.redirect_hosts.append(host)
        newest_access: dict[Any, datetime] = {
            client_id: newest
            for client_id, newest in access.values_list("client")
            .annotate(newest=Max("created_at"))
            .values_list("client", "newest")
        }
        newest_refresh: dict[Any, datetime] = {
            client_id: newest
            for client_id, newest in refresh.values_list("client")
            .annotate(newest=Max("created_at"))
            .values_list("client", "newest")
        }
        for client_id, connection in by_client.items():
            newest = newest_access.get(client_id) or newest_refresh.get(client_id)
            if newest is not None:
                connection.last_active_at = newest
        return sorted(by_client.values(), key=lambda c: c.connected_at, reverse=True)

    @classmethod
    def get(cls, user, pk) -> "Connection | None":
        """Return the person's connection to the client with key ``pk``, if any."""
        return next((c for c in cls.for_user(user) if c.pk == int(pk)), None)

    def disconnect(self) -> None:
        """Revoke every live token this client holds for the person.

        An access or refresh token that was already revoked keeps its first
        time. Nothing else is written.
        """
        now = timezone.now()
        with transaction.atomic():
            for model in (AccessToken, RefreshToken):
                model.objects.filter(
                    user=self.user, client=self.client, revoked_at__isnull=True
                ).update(revoked_at=now)
