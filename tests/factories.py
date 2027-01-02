"""One factory per model the tests build."""

import os
from datetime import timedelta
from importlib import import_module
from pathlib import Path

import factory
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from allauth.mfa.webauthn.internal.auth import WebAuthn
from allauth.socialaccount.models import SocialAccount
from allauth.usersessions.models import UserSession
from django.conf import settings
from django.contrib.auth import (
    BACKEND_SESSION_KEY,
    HASH_SESSION_KEY,
    SESSION_KEY,
    get_user_model,
)
from django.utils import timezone
from django_mcpz import tokens
from django_mcpz.oauth.auth import oauth_auth
from django_mcpz.oauth.models import (
    AccessToken,
    AuthorizationCode,
    Client,
    RefreshToken,
)
from django_mcpz.server import Icon, MCPServer
from factory.django import DjangoModelFactory
from fido2 import cbor
from fido2.utils import websafe_encode
from fido2.webauthn import AttestedCredentialData, AuthenticatorData
from knox.models import get_token_model
from organizations.models import Organization, OrganizationInvitation

from demo.models import PhoneNumber

PASSWORD = "password"
HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
ASSISTANT_GUIDE = Path(__file__).parents[1] / "docs" / "developer" / "ai-assistant.md"


def registration_response(passkey: bool) -> dict:
    """A registration response the way a browser sends it, and fido2 parses it.

    allauth parses every stored security key before it starts an authentication
    or a registration, so the stored credential has to be well formed. The key
    is a fixed test key. ``credProps.rk`` is what tells a passkey from a
    security key.
    """
    public_key = {1: 2, 3: -7, -1: 1, -2: os.urandom(32), -3: os.urandom(32)}
    credential_id = os.urandom(16)
    credential_data = AttestedCredentialData.create(
        bytes(16), credential_id, public_key
    )
    auth_data = AuthenticatorData.create(
        bytes(32),
        AuthenticatorData.FLAG.UP | AuthenticatorData.FLAG.AT,
        0,
        credential_data,
    )
    attestation = cbor.encode({"fmt": "none", "attStmt": {}, "authData": auth_data})
    client_data = (
        b'{"type":"webauthn.create","challenge":"AAAA","origin":"http://testserver"}'
    )
    return {
        "id": websafe_encode(credential_id),
        "rawId": websafe_encode(credential_id),
        "type": "public-key",
        "response": {
            "clientDataJSON": websafe_encode(client_data),
            "attestationObject": websafe_encode(attestation),
        },
        "clientExtensionResults": {"credProps": {"rk": passkey}},
    }


class UserFactory(DjangoModelFactory):
    """An ordinary account whose password is ``password``, like the demo's."""

    class Meta:
        model = get_user_model()
        django_get_or_create = ("username",)

    username = factory.Sequence(lambda n: f"person{n}@example.com")
    email = factory.LazyAttribute(lambda user: user.username)
    password = factory.PostGenerationMethodCall("set_password", PASSWORD)


class EmailAddressFactory(DjangoModelFactory):
    """A verified, primary address for a user, which is what sign-in needs."""

    class Meta:
        model = EmailAddress

    user = factory.SubFactory(UserFactory)
    email = factory.LazyAttribute(lambda address: address.user.email)
    verified = True
    primary = True


class PhoneNumberFactory(DjangoModelFactory):
    """A verified phone number for a user."""

    class Meta:
        model = PhoneNumber

    user = factory.SubFactory(UserFactory)
    number = factory.Sequence(lambda n: f"+4915100{n:06d}")
    verified = True


class SocialAccountFactory(DjangoModelFactory):
    """An account connected through allauth's test provider."""

    class Meta:
        model = SocialAccount

    user = factory.SubFactory(UserFactory)
    provider = "dummy"
    uid = factory.Sequence(lambda n: str(5000 + n))


class AuthenticatorFactory(DjangoModelFactory):
    """A second factor for a user, built through allauth's own activation.

    An authenticator app by default. The ``recovery_codes`` trait makes the
    person's recovery codes instead, and the ``webauthn`` trait a security key
    called ``key_name`` that is a passkey when ``passkey`` is set. All go through
    the calls allauth's views make, so the stored data is exactly what a real
    activation stores.
    """

    class Meta:
        model = Authenticator

    class Params:
        recovery_codes = factory.Trait(type=Authenticator.Type.RECOVERY_CODES)
        webauthn = factory.Trait(type=Authenticator.Type.WEBAUTHN)

    user = factory.SubFactory(UserFactory)
    type = Authenticator.Type.TOTP
    # Not model fields: read and removed in ``_create``.
    secret = factory.LazyFunction(generate_totp_secret)
    key_name = factory.Sequence(lambda n: f"Key {n}")
    passkey = False

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        user, secret = kwargs["user"], kwargs.pop("secret")
        key_name, passkey = kwargs.pop("key_name"), kwargs.pop("passkey")
        if kwargs["type"] == Authenticator.Type.RECOVERY_CODES:
            return RecoveryCodes.activate(user).instance
        if kwargs["type"] == Authenticator.Type.WEBAUTHN:
            return WebAuthn.add(user, key_name, registration_response(passkey)).instance
        return TOTP.activate(user, secret).instance


class UserSessionFactory(DjangoModelFactory):
    """A signed-in session for a user that no test client holds.

    Its ``session_key`` is a saved Django session carrying the user's id,
    backend and auth hash, which is what allauth needs to keep the row when it
    lists a user's sessions. A client that signs in gets its row from allauth's
    middleware on its first request, so never build one for a client's key.
    """

    class Meta:
        model = UserSession

    user = factory.SubFactory(UserFactory)
    ip = "192.0.2.1"
    user_agent = "Mozilla/5.0 (X11; Linux x86_64) Firefox/130.0"
    session_key = factory.LazyAttribute(
        lambda row: UserSessionFactory.save_django_session(row.user)
    )

    @staticmethod
    def save_django_session(user) -> str:
        """Save a Django session signed in as ``user`` and return its key."""
        store = import_module(settings.SESSION_ENGINE).SessionStore()
        store[SESSION_KEY] = user._meta.pk.value_to_string(user)
        store[BACKEND_SESSION_KEY] = settings.AUTHENTICATION_BACKENDS[0]
        store[HASH_SESSION_KEY] = user.get_session_auth_hash()
        store.save()
        return store.session_key


class AuthTokenFactory(DjangoModelFactory):
    """An API token for a user, built through knox's own manager.

    The instance keeps the complete value in ``token``, which knox shows once
    and never stores, so a test can send it. ``expiry`` is the moment the token
    stops working, ``None`` for a token that never does, and ``created`` the
    moment it was made. knox sets both itself, so an override is written after
    its manager returns.
    """

    class Meta:
        model = get_token_model()

    user = factory.SubFactory(UserFactory)
    expiry = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    created = None

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        expiry, created = kwargs.pop("expiry"), kwargs.pop("created")
        instance, token = model_class.objects.create(**kwargs)
        changes = {"expiry": expiry}
        if created is not None:
            changes["created"] = created
        model_class.objects.filter(pk=instance.pk).update(**changes)
        instance.refresh_from_db()
        instance.token = token
        return instance


class ClientFactory(DjangoModelFactory):
    """An OAuth client registered with django-mcpz, as an assistant registers itself.

    ``conftest.py`` has the two kinds a test usually wants: ``published_client``
    and ``registered_client``.
    """

    class Meta:
        model = Client

    client_id = factory.Sequence(lambda n: f"client-{n}")
    kind = Client.Kind.REGISTERED
    name = factory.Sequence(lambda n: f"Assistant {n}")
    redirect_uris = factory.LazyAttribute(
        lambda client: [f"https://{client.client_id}.example.com/callback"]
    )


class AuthorizationCodeFactory(DjangoModelFactory):
    """The code django-mcpz issues when a person approves, before it is exchanged.

    ``expires_at``, ``used_at`` and ``created_at`` are overridable.
    """

    class Meta:
        model = AuthorizationCode

    digest = factory.LazyFunction(lambda: tokens.sha256_hex(tokens.generate()))
    client = factory.SubFactory(ClientFactory)
    user = factory.SubFactory(UserFactory)
    redirect_uri = factory.LazyAttribute(lambda code: code.client.redirect_uris[0])
    code_challenge = "challenge"
    resource = "https://testserver/mcp"
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(minutes=10))
    used_at = None


class AccessTokenFactory(DjangoModelFactory):
    """A bearer token for the MCP server, stored by digest as django-mcpz stores it.

    The instance keeps the plain value in ``value``, which django-mcpz never
    stores, so a test can send it. ``expires_at``, ``revoked_at`` and
    ``created_at`` are overridable.
    """

    class Meta:
        model = AccessToken

    client = factory.SubFactory(ClientFactory)
    user = factory.SubFactory(UserFactory)
    resource = "https://testserver/mcp"
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=1))
    revoked_at = None

    @classmethod
    def create(cls, **kwargs):
        """Store the digest of a fresh value and keep the value on the instance."""
        value = kwargs.pop("value", None) or tokens.generate()
        instance = super().create(digest=tokens.sha256_hex(value), **kwargs)
        instance.value = value
        return instance


class RefreshTokenFactory(AccessTokenFactory):
    """A refresh token with the access token it was issued beside.

    The access token is of the same person and client. ``used_at`` is
    overridable too.
    """

    class Meta:
        model = RefreshToken

    access_token = factory.LazyAttribute(
        lambda token: AccessTokenFactory(user=token.user, client=token.client)
    )
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    used_at = None


def approve(user, client, *, exchanged=True, created_at=None, redirect_uri=None):
    """Approve ``client`` for ``user`` and, by default, exchange the code."""
    when = created_at or timezone.now() - DAY
    fields = {"redirect_uri": redirect_uri} if redirect_uri else {}
    return AuthorizationCodeFactory(
        user=user,
        client=client,
        created_at=when,
        used_at=when if exchanged else None,
        **fields,
    )


def issue(code, *, created_at=None, **fields):
    """Issue an access token and its refresh token from ``code``."""
    when = created_at or timezone.now() - HOUR
    access = AccessTokenFactory(
        user=code.user, client=code.client, code=code, created_at=when, **fields
    )
    refresh = RefreshTokenFactory(
        user=code.user,
        client=code.client,
        code=code,
        access_token=access,
        created_at=when,
    )
    return access, refresh


def build_server(title: str | None = "Notes") -> MCPServer:
    """Return a server behind the OAuth check, with an icon, and three tools."""
    server = MCPServer(
        name="notes",
        title=title,
        version="1",
        auth=oauth_auth,
        icons=[Icon(path="/icon.png")],
    )

    @server.tool(
        title="Read notes",
        description="Lists notes.",
        read_only=True,
        icons=[Icon(path="/read.png")],
    )
    def read_notes(request) -> dict:
        return {}

    @server.tool(description="Adds a note.")
    def add_note(request) -> dict:
        return {}

    @server.tool(title="Staff only", description="Hidden.", permission=lambda r: False)
    def staff_only(request) -> dict:
        return {}

    return server


def entry_of(menu, name: str):
    """Return the visible entry called ``name`` and the section it is drawn in."""
    for child in menu.visible_children:
        if child.name == name:
            return child, None
        for entry in child.visible_children:
            if entry.name == name:
                return entry, child
    raise AssertionError(f"no entry called {name}")


def readme_example(heading: str) -> str:
    """Return the first fenced block under the guide's heading ``heading``."""
    text = ASSISTANT_GUIDE.read_text()
    after = text.split(f"### {heading}\n", 1)[1]
    return after.split("```", 2)[1].split("\n", 1)[1]


class OrganizationFactory(DjangoModelFactory):
    """An organisation and its owner, who is also an admin of it.

    ``owner`` is a user to make the owner, and a new user when not given.
    django-organizations makes the first person added to an organisation its
    owner and an admin, so the hook adds that person through the model's own
    ``add_user``.
    """

    class Meta:
        model = Organization
        skip_postgeneration_save = True

    name = factory.Sequence(lambda n: f"Organisation {n}")

    @factory.post_generation
    def owner(self, create, extracted, **kwargs):
        """Make ``extracted``, or a new user, the organisation's owner."""
        if not create:
            return
        self.add_user(extracted or UserFactory())


class InvitationFactory(DjangoModelFactory):
    """A pending invitation to an address, sent by a member of the organisation.

    ``invitee`` is left empty, as it is until someone accepts.
    """

    class Meta:
        model = OrganizationInvitation

    organization = factory.SubFactory(OrganizationFactory)
    invited_by = factory.LazyAttribute(
        lambda invitation: invitation.organization.owner.organization_user.user
    )
    invitee_identifier = factory.Sequence(lambda n: f"invited{n}@example.com")
    invitee = None
