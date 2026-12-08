"""A person's connected assistants, read from django-mcpz's own tables.

A connection is a client holding a token of the person's that is live or can
still be refreshed. An approval whose code was never exchanged has no token, so
it is never a connection.
"""

from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import urlsplit

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django_mcpz.oauth.models import AccessToken, AuthorizationCode, Client, RefreshToken

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


@dataclass
class Connection:
    client: Client
    connected_at: datetime
    last_active_at: datetime
    redirect_hosts: list[str] = field(default_factory=list)

    @property
    def pk(self) -> int:
        return self.client.pk

    @property
    def name(self) -> str:
        if self.client.name:
            return self.client.name
        return self.redirect_hosts[0] if self.redirect_hosts else self.client.client_id

    @property
    def is_local(self) -> bool:
        return all(host in LOCAL_HOSTS for host in self.redirect_hosts)

    @property
    def source(self) -> str:
        """Where the assistant's name comes from: see ``client_source``."""
        return client_source(self.client, local=self.is_local)

    @property
    def publisher(self) -> str:
        return publisher(self.client)


def publisher(client: Client) -> str:
    """The host a client's metadata document is served from, or "" for one that registered itself."""
    if client.kind != Client.Kind.METADATA:
        return ""
    return urlsplit(client.client_id).hostname or ""


def client_source(client: Client, *, local: bool) -> str:
    """Where a client's name comes from, as django-mcpz records it.

    - ``"published"``: the client ID is the address of a metadata document,
      fetched by django-mcpz, so the name is what that site publishes.
    - ``"local"``: the client registered itself and sends the browser back to
      this computer, so it is an app the person runs.
    - ``"self_registered"``: the client registered itself and sends the browser
      to some other site, so its name is only what it calls itself.
    """
    if client.kind == Client.Kind.METADATA:
        return "published"
    return "local" if local else "self_registered"


def _live_tokens(user):
    now = timezone.now()
    access = AccessToken.objects.filter(user=user, revoked_at__isnull=True, expires_at__gt=now)
    refresh = RefreshToken.objects.filter(
        user=user, revoked_at__isnull=True, used_at__isnull=True, expires_at__gt=now
    )
    return access, refresh


def connections_for(user) -> list[Connection]:
    """The person's connections, newest first."""
    access, refresh = _live_tokens(user)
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
        connected = code.used_at or code.created_at
        connection = by_client.get(code.client_id)
        if connection is None:
            by_client[code.client_id] = Connection(
                client=code.client,
                connected_at=connected,
                last_active_at=connected,
                redirect_hosts=[host],
            )
        elif host not in connection.redirect_hosts:
            connection.redirect_hosts.append(host)
    for connection in by_client.values():
        newest = (
            access.filter(client=connection.client).order_by("-created_at").first()
            or refresh.filter(client=connection.client).order_by("-created_at").first()
        )
        if newest is not None:
            connection.last_active_at = newest.created_at
    return sorted(by_client.values(), key=lambda c: c.connected_at, reverse=True)


def connection_for(user, client_pk) -> Connection | None:
    return next((c for c in connections_for(user) if c.pk == int(client_pk)), None)


def disconnect(user, client: Client) -> None:
    """Revoke every token the client holds for the person, at once."""
    now = timezone.now()
    with transaction.atomic():
        AccessToken.objects.filter(user=user, client=client, revoked_at__isnull=True).update(revoked_at=now)
        RefreshToken.objects.filter(user=user, client=client, revoked_at__isnull=True).update(revoked_at=now)
