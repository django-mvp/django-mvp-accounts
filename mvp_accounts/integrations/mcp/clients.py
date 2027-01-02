"""The kinds of AI assistant client, and what each one displays."""

from collections.abc import Iterable
from enum import Enum
from typing import NamedTuple
from urllib.parse import urlsplit

from django_mcpz.oauth.conf import LOCAL_HOSTS
from django_mcpz.oauth.models import Client

__all__ = ["ClientKind"]


class Display(NamedTuple):
    """What a template draws for a kind: a colour name and an icon name.

    Either is empty when the kind draws none.
    """

    colour: str
    icon: str


class ClientKind(Enum):
    """Where an assistant's name comes from, as django-mcpz records it.

    A published client's ID is the address of a metadata document its site
    serves, so its name is what that site publishes. Anyone who owns a domain
    can publish any name, so no kind vouches for a name and a published client
    draws neither a colour nor an icon. A local client registered
    itself and sends the browser back to this computer, so it is an app the
    person runs. A self-registered client sent the browser to another site, so
    its name is only what it calls itself.
    """

    PUBLISHED = "published"
    LOCAL = "local"
    SELF_REGISTERED = "self_registered"

    @classmethod
    def of(cls, client: Client, redirect_hosts: Iterable[str]) -> "ClientKind":
        """Return the kind of ``client`` approved with ``redirect_hosts``.

        Args:
            client: The OAuth client.
            redirect_hosts: Every host the client's person was sent back to. The
                client is local only when there is at least one and each is a
                local host.

        Returns:
            The kind.
        """
        if client.kind == Client.Kind.METADATA:
            return cls.PUBLISHED
        hosts = list(redirect_hosts)
        if hosts and all(host in LOCAL_HOSTS for host in hosts):
            return cls.LOCAL
        return cls.SELF_REGISTERED

    @classmethod
    def publisher(cls, client: Client) -> str:
        """Return the host a published client's ID is served from, else ``""``."""
        if cls.of(client, []) is not cls.PUBLISHED:
            return ""
        return urlsplit(client.client_id).hostname or ""

    @property
    def source(self) -> str:
        """The value of the ``data-source`` attribute a template marks it with."""
        return self.value

    @property
    def colour(self) -> str:
        """The badge's colour name, empty for the default."""
        return DISPLAY[self].colour

    @property
    def icon(self) -> str:
        """The icon name the badge draws, empty when it draws none."""
        return DISPLAY[self].icon


DISPLAY = {
    ClientKind.PUBLISHED: Display(colour="", icon=""),
    ClientKind.LOCAL: Display(colour="", icon="local-agent"),
    ClientKind.SELF_REGISTERED: Display(colour="warning", icon="warning"),
}
