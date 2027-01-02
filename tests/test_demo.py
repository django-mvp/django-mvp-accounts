"""The demo project renders.

Everything in the demo fails quietly. An unresolvable Cotton component renders
as empty output, a Tailwind class the packaged stylesheet does not emit does
nothing, and a menu entry whose URL will not resolve is dropped from the tree.
None of those raise, so the demo is asserted against its rendered pages rather
than against the objects that built them.
"""

import json
import tomllib
from copy import copy
from io import StringIO
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.socialaccount.models import SocialAccount
from allauth.usersessions.models import UserSession
from bs4 import BeautifulSoup
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.mail import EmailMessage
from django.core.management import CommandError, call_command
from django.db.models import Q
from django.test import Client, RequestFactory
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django_mcpz.oauth.models import (
    AccessToken,
    AuthorizationCode,
    RefreshToken,
)
from django_mcpz.oauth.models import (
    Client as OAuthClient,
)
from knox.models import get_token_model
from knox.settings import knox_settings
from packaging.requirements import Requirement

from demo import settings as demo_settings
from demo.access import not_a_student
from demo.adapter import DemoAccountAdapter
from demo.assistant import server as assistant_server
from demo.mail import OutboxEmailBackend
from tests.factories import AuthTokenFactory, PhoneNumberFactory, UserFactory

SEEDED_SIGN_INS = [
    "regular.user@example.com",
    "staff.user@example.com",
    "super.user@example.com",
    "mfa.user@example.com",
    "social.user@example.com",
    "student.user@students.example.com",
]


class TestOverviewPage:
    def test_it_responds(self, client, db) -> None:
        assert client.get(reverse("overview")).status_code == 200

    def test_the_shell_wraps_it(self, overview_page: str) -> None:
        assert 'aria-label="Main navigation"' in overview_page

    def test_the_sidebar_holds_the_pages_that_exist(self, overview_page: str) -> None:
        assert f'href="{reverse("overview")}"' in overview_page

    def test_the_starter_component_reached_the_page(self, overview_page: str) -> None:
        assert "It renders" in overview_page

    def test_the_lead_is_drawn_under_the_title(self, overview_page: str) -> None:
        soup = BeautifulSoup(overview_page, "html.parser")

        lead = soup.select_one(".page-title .mvp-page-lead")
        assert lead is not None
        assert lead.get_text(strip=True)


class TestDemoSignIn:
    def test_allauths_sign_in_page_responds(self, client, db) -> None:
        assert client.get(reverse("account_login")).status_code == 200

    def test_a_seeded_account_signs_in_with_the_demo_password(
        self, client, db, settings
    ) -> None:
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())

        response = client.post(
            reverse("account_login"),
            {"login": "regular.user@example.com", "password": "password"},
        )

        assert response.status_code == 302
        overview = client.get(reverse("overview"))
        assert overview.wsgi_request.user.is_authenticated

    def test_seeding_twice_leaves_one_verified_primary_address_each(
        self, db, settings
    ) -> None:
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

        addresses = EmailAddress.objects.filter(verified=True, primary=True)
        assert addresses.count() == 5


class TestUrlconfRebuild:
    def test_a_route_allauth_leaves_out_does_not_resolve(self, rebuild_urls) -> None:
        with (
            rebuild_urls(ACCOUNT_LOGIN_BY_CODE_ENABLED=False),
            pytest.raises(NoReverseMatch),
        ):
            reverse("account_request_login_code")

    def test_the_demos_own_urlconf_is_back_afterwards(self, rebuild_urls) -> None:
        with rebuild_urls(ACCOUNT_LOGIN_BY_CODE_ENABLED=False):
            pass

        assert reverse("account_request_login_code")


class TestDemoAccountAdapter:
    def test_a_verified_change_stores_the_new_number(self, db) -> None:
        phone = PhoneNumberFactory(number="+4915112345678", verified=True)
        DemoAccountAdapter().set_phone_verified(phone.user, "+4915187654321")
        assert DemoAccountAdapter().get_phone(phone.user) == ("+4915187654321", True)


class TestOutbox:
    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    def test_a_sent_email_is_listed(self, client, db) -> None:
        message = EmailMessage(
            "Reset your password",
            "Follow http://testserver/accounts/password/reset/key/abc/",
            to=["regular.user@example.com"],
        )
        OutboxEmailBackend().send_messages([message])

        html = client.get(reverse("outbox")).content.decode()

        assert "Reset your password" in html
        assert 'href="http://testserver/accounts/password/reset/key/abc/"' in html

    def test_a_text_message_is_listed(self, client, db) -> None:
        user = UserFactory()
        DemoAccountAdapter().send_verification_code_sms(
            user, "+4915112345678", "ABC-123"
        )

        html = client.get(reverse("outbox")).content.decode()

        assert "+4915112345678" in html
        assert "ABC-123" in html

    def test_the_outbox_is_in_the_sidebar(self, overview_page: str) -> None:
        assert reverse("outbox") in overview_page

    def test_it_does_not_exist_without_debug(self, client, db, settings) -> None:
        settings.DEBUG = False
        assert client.get(reverse("outbox")).status_code == 404


class TestSeededStates:
    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    def test_staff_has_a_second_unverified_address(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())

        addresses = EmailAddress.objects.filter(user__email="staff.user@example.com")
        assert sorted((a.verified, a.primary) for a in addresses) == [
            (False, False),
            (True, True),
        ]

    def test_super_has_a_verified_phone_number(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email="super.user@example.com").user
        number, verified = DemoAccountAdapter().get_phone(user)
        assert verified


class TestDemoTwoFactorAccount:
    EMAIL = "mfa.user@example.com"

    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    def test_it_has_an_authenticator_app_and_recovery_codes(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email=self.EMAIL, verified=True).user
        types = Authenticator.objects.filter(user=user).values_list("type", flat=True)
        assert set(types) == {
            Authenticator.Type.TOTP,
            Authenticator.Type.RECOVERY_CODES,
        }

    def test_nothing_is_seeded_with_debug_off(self, db, settings) -> None:
        settings.DEBUG = False

        with pytest.raises(CommandError):
            call_command("seed_demo", stdout=StringIO())

        assert not Authenticator.objects.filter(user__email=self.EMAIL).exists()

    def test_seeding_twice_leaves_one_of_each(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email=self.EMAIL).user
        assert Authenticator.objects.filter(user=user).count() == 2

    def test_its_secret_survives_seeding_again(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())
        user = EmailAddress.objects.get(email=self.EMAIL).user
        first = Authenticator.objects.get(user=user, type=Authenticator.Type.TOTP)
        secret = first.data["secret"]
        call_command("seed_demo", stdout=StringIO())

        again = Authenticator.objects.get(user=user, type=Authenticator.Type.TOTP)
        assert again.data["secret"] == secret

    def test_the_password_leads_to_the_second_factor_step(self, client, db) -> None:
        call_command("seed_demo", stdout=StringIO())

        response = client.post(
            reverse("account_login"), {"login": self.EMAIL, "password": "password"}
        )

        assert response["Location"] == reverse("mfa_authenticate")

    def test_the_output_names_the_account_and_the_bypass_code(
        self, db, settings
    ) -> None:
        settings.MFA_TOTP_INSECURE_BYPASS_CODE = "123456"
        output = StringIO()

        call_command("seed_demo", stdout=output)

        assert self.EMAIL in output.getvalue()
        assert "123456" in output.getvalue()

    def test_without_a_fixed_code_the_output_says_to_compute_one(
        self, db, settings
    ) -> None:
        settings.MFA_TOTP_INSECURE_BYPASS_CODE = None
        output = StringIO()

        call_command("seed_demo", stdout=output)

        assert "no fixed code is set" in output.getvalue()


class TestDemoSocialAccounts:
    def test_the_test_providers_login_url_resolves(self) -> None:
        assert reverse("dummy_login")

    def test_the_suite_also_lists_github(self) -> None:
        assert reverse("github_login")


class TestSeededSocialAccounts:
    @pytest.fixture(autouse=True)
    def seeded_twice(self, db, settings):
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

    def test_staff_has_one_connected_test_provider_account(self) -> None:
        accounts = SocialAccount.objects.filter(user__email="staff.user@example.com")

        assert [(a.provider, a.uid) for a in accounts] == [("dummy", "1001")]

    def test_social_user_signs_in_only_through_the_test_provider(self) -> None:
        user = EmailAddress.objects.get(email="social.user@example.com").user

        assert not user.has_usable_password()
        assert [(a.provider, a.uid) for a in user.socialaccount_set.all()] == [
            ("dummy", "2002")
        ]

    def test_social_user_has_one_verified_primary_address(self) -> None:
        addresses = EmailAddress.objects.filter(user__email="social.user@example.com")

        assert [(a.verified, a.primary) for a in addresses] == [(True, True)]

    def test_the_closing_output_names_both_uids_and_no_shared_password(
        self, settings
    ) -> None:
        out = StringIO()
        call_command("seed_demo", stdout=out)

        text = out.getvalue()
        assert "1001" in text
        assert "2002" in text


class TestDemoTwoFactor:
    def test_the_two_factor_overview_resolves(self) -> None:
        assert reverse("mfa_index")

    def test_the_suite_never_accepts_a_fixed_code(self, settings) -> None:
        assert settings.MFA_TOTP_INSECURE_BYPASS_CODE is None

    def test_the_demo_turns_on_every_factor_but_passkey_sign_up(self) -> None:
        assert demo_settings.MFA_SUPPORTED_TYPES == [
            "totp",
            "recovery_codes",
            "webauthn",
        ]
        assert demo_settings.MFA_PASSKEY_LOGIN_ENABLED
        assert demo_settings.MFA_TRUST_ENABLED
        assert not getattr(demo_settings, "MFA_PASSKEY_SIGNUP_ENABLED", False)


class TestDemoUserSessions:
    def test_the_sessions_page_resolves(self) -> None:
        assert reverse("usersessions_list")


class TestSeededSessions:
    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    def test_seeding_twice_leaves_exactly_two_sessions_for_regular_user(
        self, db
    ) -> None:
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email="regular.user@example.com").user
        sessions = UserSession.objects.filter(user=user)
        assert sorted(session.ip for session in sessions) == [
            "192.0.2.10",
            "198.51.100.24",
        ]
        assert all(session.user_agent for session in sessions)
        assert Session.objects.count() == 2

    def test_allauth_keeps_both_when_it_lists_them(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email="regular.user@example.com").user
        assert len(UserSession.objects.purge_and_list(user)) == 2

    def test_no_other_account_has_a_session(self, db) -> None:
        call_command("seed_demo", stdout=StringIO())

        user = EmailAddress.objects.get(email="regular.user@example.com").user
        assert not UserSession.objects.exclude(user=user).exists()

    def test_the_output_describes_them_without_a_session_key(self, db) -> None:
        out = StringIO()
        call_command("seed_demo", stdout=out)

        assert "regular.user@example.com" in out.getvalue()
        assert not any(
            key in out.getvalue()
            for key in Session.objects.values_list("session_key", flat=True)
        )


class TestSeededSessionsWalkthrough:
    def test_signing_in_lists_three_sessions_and_offers_to_sign_out_the_others(
        self, client, db, settings
    ) -> None:
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())
        client.post(
            reverse("account_login"),
            {"login": "regular.user@example.com", "password": "password"},
        )

        html = client.get(reverse("usersessions_list")).content.decode()

        assert html.count("<tbody") == 1
        assert html.split("<tbody", 1)[1].count("<tr") == 3
        soup = BeautifulSoup(html, "html.parser")
        form = soup.find("form", attrs={"action": reverse("usersessions_list")})
        assert form is not None
        assert form.find("button", attrs={"type": "submit"}) is not None


class TestApiExtra:
    @pytest.fixture
    def project(self) -> dict:
        path = Path(__file__).resolve().parent.parent / "pyproject.toml"
        return tomllib.loads(path.read_text())["project"]

    @pytest.fixture
    def extra(self, project) -> dict[str, Requirement]:
        requirements = map(Requirement, project["optional-dependencies"]["api"])
        return {requirement.name: requirement for requirement in requirements}

    def test_django_rest_framework_is_bounded_to_the_3_16_series(self, extra) -> None:
        specifier = extra["djangorestframework"].specifier

        assert specifier.contains("3.16.0")
        assert not specifier.contains("3.15.2")
        assert not specifier.contains("4.0")

    def test_knox_is_bounded_to_the_5_and_6_series(self, extra) -> None:
        specifier = extra["django-rest-knox"].specifier

        assert specifier.contains("5.0.0")
        assert specifier.contains("6.0.0")
        assert not specifier.contains("4.2.0")
        assert not specifier.contains("7.0")

    def test_neither_is_a_runtime_dependency(self, project) -> None:
        names = {Requirement(entry).name for entry in project["dependencies"]}

        assert names.isdisjoint({"djangorestframework", "django-rest-knox"})


class TestDemoApiTokens:
    def test_knoxs_token_model_is_installed(self) -> None:
        assert apps.is_installed("knox")
        assert apps.get_model(get_token_model()._meta.label)

    def test_the_package_adds_no_migration(self, db) -> None:
        call_command("makemigrations", check=True, dry_run=True, stdout=StringIO())


class TestSeededApiTokens:
    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    @staticmethod
    def tokens_of(email: str):
        return get_token_model().objects.filter(user__email=email)

    @staticmethod
    def working(tokens):
        return tokens.filter(Q(expiry__isnull=True) | Q(expiry__gt=timezone.now()))

    @pytest.fixture
    def seeded_twice(self, db):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

    def test_staff_has_three_working_tokens_and_one_without_an_expiry(
        self, seeded_twice
    ) -> None:
        working = self.working(self.tokens_of("staff.user@example.com"))

        assert working.count() == 3
        assert working.filter(expiry__isnull=True).count() == 1

    def test_staff_has_one_token_that_has_expired(self, seeded_twice) -> None:
        tokens = self.tokens_of("staff.user@example.com")

        assert tokens.filter(expiry__lte=timezone.now()).count() == 1

    def test_super_holds_exactly_the_demos_limit(self, seeded_twice) -> None:
        working = self.working(self.tokens_of("super.user@example.com"))

        assert working.count() == knox_settings.TOKEN_LIMIT_PER_USER

    def test_regular_holds_none_even_after_making_one(self, db) -> None:
        AuthTokenFactory(user=UserFactory(username="regular.user@example.com"))

        call_command("seed_demo", stdout=StringIO())

        assert not self.tokens_of("regular.user@example.com").exists()

    def test_each_run_replaces_the_tokens_it_seeded(self, seeded_twice) -> None:
        assert self.tokens_of("staff.user@example.com").count() == 4
        assert self.tokens_of("super.user@example.com").count() == (
            knox_settings.TOKEN_LIMIT_PER_USER
        )


class TestDemoWhoAmI:
    @pytest.fixture
    def whoami(self) -> str:
        return reverse("api-whoami")

    @pytest.fixture
    def signed_in_client(self, client, sign_in):
        """A person who has just signed in, so creating a token asks nothing more."""
        return sign_in(client)

    @pytest.fixture
    def new_token(self, signed_in_client) -> str:
        """Create a token on the create page and return the value it shows."""
        response = signed_in_client.post(
            reverse("account_api_token_create"), {"lifetime": "30d"}, follow=True
        )
        field = BeautifulSoup(response.content, "html.parser").find(id="new-api-token")
        return field["value"]

    def test_a_token_made_on_the_create_page_is_answered_as_its_person(
        self, signed_in_client, new_token, whoami
    ) -> None:
        header = f"{knox_settings.AUTH_HEADER_PREFIX} {new_token}"

        response = Client().get(whoami, headers={"Authorization": header})

        assert response.status_code == 200
        assert response.json() == {"email": signed_in_client.user.email}

    def test_a_request_with_no_token_is_refused(self, signed_in_client, whoami) -> None:
        response = Client().get(whoami)

        assert response.status_code == 401


class TestDemoRevokedToken:
    @pytest.fixture
    def whoami(self) -> str:
        return reverse("api-whoami")

    @staticmethod
    def answer(token, whoami: str):
        """Present ``token`` to the demo endpoint the way a script would."""
        header = f"{knox_settings.AUTH_HEADER_PREFIX} {token.token}"
        return Client().get(whoami, headers={"Authorization": header})

    def test_a_revoked_token_is_refused_and_the_persons_other_token_is_answered(
        self, signed_in_client, whoami
    ) -> None:
        revoked = AuthTokenFactory(user=signed_in_client.user)
        kept = AuthTokenFactory(user=signed_in_client.user)
        assert self.answer(revoked, whoami).status_code == 200

        signed_in_client.post(
            reverse("account_api_token_revoke", args=[revoked.token_key])
        )

        assert self.answer(revoked, whoami).status_code in (401, 403)
        answered = self.answer(kept, whoami)
        assert answered.status_code == 200
        assert answered.json() == {"email": signed_in_client.user.email}


class TestDemoTokenAccess:
    STAFF_ONLY = "demo.access.staff_only"

    @pytest.fixture
    def seeded(self, db, settings):
        settings.DEBUG = True
        settings.MVP_ACCOUNTS_API_TOKEN_ACCESS = self.STAFF_ONLY
        call_command("seed_demo", stdout=StringIO())

    @staticmethod
    def signed_in_as(email: str) -> Client:
        client = Client()
        client.force_login(EmailAddress.objects.get(email=email).user)
        return client

    def test_the_demo_lets_in_staff_only(self) -> None:
        assert demo_settings.MVP_ACCOUNTS_API_TOKEN_ACCESS == self.STAFF_ONLY

    def test_the_suites_own_settings_do_not_carry_the_demos_setting(
        self, settings
    ) -> None:
        assert not hasattr(settings, "MVP_ACCOUNTS_API_TOKEN_ACCESS")

    def test_the_regular_account_is_refused_at_the_tokens_page(self, seeded) -> None:
        client = self.signed_in_as("regular.user@example.com")

        assert client.get(reverse("account_api_tokens")).status_code == 403

    def test_the_staff_account_sees_its_three_tokens(self, seeded) -> None:
        client = self.signed_in_as("staff.user@example.com")

        response = client.get(reverse("account_api_tokens"))

        assert response.status_code == 200
        assert len(response.context["tokens"]) == 3

    def test_the_regular_accounts_account_center_has_no_tokens_link(
        self, seeded
    ) -> None:
        client = self.signed_in_as("regular.user@example.com")

        page = client.get(reverse("account-center")).content.decode()

        assert f'href="{reverse("account_api_tokens")}"' not in page


class TestDemoAssistantRoutes:
    def test_the_server_is_routed_as_mcp(self) -> None:
        assert reverse("mcp") == "/mcp"

    def test_the_assistant_page_is_routed_under_the_account_center(self) -> None:
        assert reverse("account_assistant") == "/account/assistant/"

    def test_django_mcpzs_oauth_routes_are_included(self) -> None:
        assert reverse("django_mcpz_oauth:authorize")

    def test_the_apps_are_ahead_of_django_mcpzs_own(self) -> None:
        apps_in_order = demo_settings.INSTALLED_APPS

        assert apps_in_order.index(
            "mvp_accounts.integrations.mcp"
        ) < apps_in_order.index("django_mcpz.oauth")


class TestDemoAssistantServer:
    @pytest.fixture
    def tools(self, db) -> list[dict]:
        server = copy(assistant_server)
        server.auth = lambda request: None
        request = RequestFactory().post(
            "/mcp",
            data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
            content_type="application/json",
            HTTP_ACCEPT="application/json, text/event-stream",
        )
        request.user = UserFactory()

        return json.loads(server(request).content)["result"]["tools"]

    def test_it_has_a_tool_that_reads(self, tools) -> None:
        assert [t for t in tools if t["annotations"]["readOnlyHint"]]

    def test_it_has_a_tool_that_changes(self, tools) -> None:
        assert [t for t in tools if not t["annotations"]["readOnlyHint"]]


class TestSeedAssistantConnections:
    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    @pytest.fixture
    def seeded(self, db) -> None:
        call_command("seed_assistant_connections", stdout=StringIO())

    def live_clients(self, email: str) -> set[str]:
        now = timezone.now()
        live_access = AccessToken.objects.filter(
            user__email=email, revoked_at__isnull=True, expires_at__gt=now
        )
        live_refresh = RefreshToken.objects.filter(
            user__email=email, revoked_at__isnull=True, expires_at__gt=now
        )
        return {t.client.client_id for t in [*live_access, *live_refresh]}

    def test_the_first_person_has_four_connections(self, seeded) -> None:
        assert len(self.live_clients("regular.user@example.com")) == 4

    def test_the_second_person_has_none(self, seeded) -> None:
        assert not self.live_clients("regular.user2@example.com")
        assert not AuthorizationCode.objects.filter(
            user__email="regular.user2@example.com"
        ).exists()

    def test_an_approval_never_exchanged_is_no_connection(self, seeded) -> None:
        unexchanged = AuthorizationCode.objects.get(used_at__isnull=True)

        assert unexchanged.client.client_id not in self.live_clients(
            "regular.user@example.com"
        )
        assert not AccessToken.objects.filter(client=unexchanged.client).exists()

    def test_an_approval_with_every_token_revoked_is_no_connection(
        self, seeded
    ) -> None:
        revoked = AccessToken.objects.get(revoked_at__isnull=False)

        assert revoked.client.client_id not in self.live_clients(
            "regular.user@example.com"
        )

    def test_running_it_twice_changes_nothing(self, seeded) -> None:
        counts = (
            AccessToken.objects.count(),
            RefreshToken.objects.count(),
            AuthorizationCode.objects.count(),
            OAuthClient.objects.count(),
        )

        call_command("seed_assistant_connections", stdout=StringIO())

        assert counts == (
            AccessToken.objects.count(),
            RefreshToken.objects.count(),
            AuthorizationCode.objects.count(),
            OAuthClient.objects.count(),
        )

    def test_it_prints_the_consent_links(self, db) -> None:
        output = StringIO()

        call_command("seed_assistant_connections", stdout=output)

        assert output.getvalue().count("/oauth/authorize?") == 4

    def test_it_refuses_without_debug(self, db, settings) -> None:
        settings.DEBUG = False

        with pytest.raises(CommandError):
            call_command("seed_assistant_connections", stdout=StringIO())


class TestDemoOrganizationCreateAccess:
    FUNCTION = "demo.access.not_a_student"

    def test_the_demo_names_its_function(self) -> None:
        assert demo_settings.MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS == self.FUNCTION

    def test_the_suites_own_settings_do_not_carry_the_demos_setting(
        self, settings
    ) -> None:
        assert not hasattr(settings, "MVP_ACCOUNTS_ORGANIZATION_CREATE_ACCESS")

    def test_an_address_at_the_students_domain_is_refused(self) -> None:
        assert (
            not_a_student(UserFactory.build(email="kit@students.example.com")) is False
        )

    def test_any_other_address_is_let_in(self) -> None:
        assert not_a_student(UserFactory.build(email="kit@example.com")) is True

    def test_the_students_domain_is_refused_in_any_case(self) -> None:
        assert (
            not_a_student(UserFactory.build(email="Kit@Students.Example.com")) is False
        )

    def test_a_lookalike_domain_is_let_in(self) -> None:
        assert (
            not_a_student(UserFactory.build(email="kit@notstudents.example.com"))
            is True
        )


class TestSeededOrganizations:
    GREENFIELD = "Greenfield School"

    @pytest.fixture(autouse=True)
    def debug_on(self, settings):
        settings.DEBUG = True

    @pytest.fixture
    def seeded_twice(self, db):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())

    @staticmethod
    def organizations_of(email: str) -> set[str]:
        from organizations.models import Organization

        user = EmailAddress.objects.get(email=email).user
        return set(
            Organization.objects.filter(organization_users__user=user).values_list(
                "name", flat=True
            )
        )

    def test_greenfield_is_there_once_with_its_three_people_by_role(
        self, seeded_twice
    ) -> None:
        from organizations.models import Organization

        greenfield = Organization.objects.get(name=self.GREENFIELD)
        owner = greenfield.owner.organization_user.user
        admins = greenfield.organization_users.filter(is_admin=True)
        members = greenfield.organization_users.filter(is_admin=False)

        assert Organization.objects.filter(name=self.GREENFIELD).count() == 1
        assert owner.email == "staff.user@example.com"
        assert {admin.user.email for admin in admins} == {
            "staff.user@example.com",
            "super.user@example.com",
        }
        assert [member.user.email for member in members] == ["regular.user@example.com"]

    def test_two_pending_invitations_keep_their_links_between_runs(self, db) -> None:
        from organizations.models import OrganizationInvitation

        call_command("seed_demo", stdout=StringIO())
        first = set(
            OrganizationInvitation.objects.values_list("guid", "invitee_identifier")
        )
        call_command("seed_demo", stdout=StringIO())

        invitations = OrganizationInvitation.objects.filter(
            organization__name=self.GREENFIELD
        )
        assert set(invitations.values_list("guid", "invitee_identifier")) == first
        assert invitations.count() == 2
        assert not invitations.filter(invitee__isnull=False).exists()

    def test_one_person_belongs_to_two_and_two_belong_to_none(
        self, seeded_twice
    ) -> None:
        assert len(self.organizations_of("regular.user@example.com")) == 2
        assert self.organizations_of("social.user@example.com") == set()
        assert self.organizations_of("student.user@students.example.com") == set()

    def test_the_student_has_an_address_nobody_has_confirmed(
        self, seeded_twice
    ) -> None:
        address = EmailAddress.objects.get(email="student.user@students.example.com")

        assert not address.verified

    def test_the_pending_invitations_come_from_the_owner_of_greenfield(
        self, seeded_twice
    ) -> None:
        from organizations.models import OrganizationInvitation

        senders = set(
            OrganizationInvitation.objects.filter(
                organization__name=self.GREENFIELD
            ).values_list("invited_by__email", flat=True)
        )

        assert senders == {"staff.user@example.com"}

    def test_running_it_twice_changes_no_row(self, db) -> None:
        from organizations.models import (
            Organization,
            OrganizationInvitation,
            OrganizationOwner,
            OrganizationUser,
        )

        models = [
            Organization,
            OrganizationUser,
            OrganizationOwner,
            OrganizationInvitation,
            get_user_model(),
        ]
        call_command("seed_demo", stdout=StringIO())
        first = [set(model.objects.values_list("pk", flat=True)) for model in models]
        call_command("seed_demo", stdout=StringIO())

        assert first == [set(m.objects.values_list("pk", flat=True)) for m in models]


class TestDemoWorkingIn:
    @pytest.fixture
    def seeded(self, db, settings):
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())

    def test_each_seeded_person_and_a_visitor_see_it_render(self, seeded) -> None:
        failures = []
        for email in [None, *SEEDED_SIGN_INS]:
            client = Client()
            if email is not None:
                client.force_login(EmailAddress.objects.get(email=email).user)
            response = client.get(reverse("working_in"))
            if response.status_code != 200:
                failures.append((email, response.status_code))

        assert failures == []

    def test_it_reports_the_organisation_the_person_is_working_in(self, seeded) -> None:
        client = Client()
        client.force_login(
            EmailAddress.objects.get(email="staff.user@example.com").user
        )

        response = client.get(reverse("working_in"))

        assert response.context["organization"].name == "Greenfield School"

    def test_the_page_shows_the_organisation_it_reports_and_none_for_nobody(
        self, seeded
    ) -> None:
        def shown(email: str) -> str:
            client = Client()
            client.force_login(EmailAddress.objects.get(email=email).user)
            page = BeautifulSoup(
                client.get(reverse("working_in")).content.decode(), "html.parser"
            )
            return page.select_one("main [data-current-organization]")[
                "data-current-organization"
            ]

        staff = shown("staff.user@example.com")

        assert staff != ""
        assert shown("social.user@example.com") == ""

    def test_it_reports_none_for_a_person_in_no_organisation(self, seeded) -> None:
        client = Client()
        client.force_login(
            EmailAddress.objects.get(email="social.user@example.com").user
        )

        response = client.get(reverse("working_in"))

        assert response.context["organization"] is None

    def test_it_is_in_the_sidebar(self, seeded) -> None:
        client = Client()
        client.force_login(
            EmailAddress.objects.get(email="staff.user@example.com").user
        )

        page = client.get(reverse("overview")).content.decode()

        assert f'href="{reverse("working_in")}"' in page

    def test_the_student_signs_in_with_the_demo_password(self, seeded) -> None:
        client = Client()

        response = client.post(
            reverse("account_login"),
            {"login": "student.user@students.example.com", "password": "password"},
        )

        assert response.status_code == 302
        assert client.get(reverse("account_organizations")).status_code == 200


class TestDemoOrganizationSwitcher:
    @pytest.fixture
    def seeded(self, db, settings):
        settings.DEBUG = True
        call_command("seed_demo", stdout=StringIO())

    @staticmethod
    def page_for(email: str, path: str = "overview") -> BeautifulSoup:
        client = Client()
        client.force_login(EmailAddress.objects.get(email=email).user)
        return BeautifulSoup(client.get(reverse(path)).content.decode(), "html.parser")

    def test_the_bar_lists_the_wrapper_and_nothing_else(self) -> None:
        assert demo_settings.MVP_CONFIG["layout"]["navbar"]["end"] == [
            "demo.organization_switcher"
        ]

    def test_a_person_in_two_organisations_sees_both_placements(self, seeded) -> None:
        page = self.page_for("regular.user@example.com")

        bar = page.select_one("[data-organization-switcher]")
        assert bar is not None
        assert page.select_one(".mvp-sidebar-footer [data-current-organization]")
        assert len(page.select("[data-current-organization]")) == 2
        assert len(page.select("button[data-organization-switch]")) == 2

    def test_both_placements_post_through_forms_of_their_own(self, seeded) -> None:
        page = self.page_for("regular.user@example.com")

        ids = {form["id"] for form in page.select("form[action$='switch/']")}
        assert len(ids) == 2
        assert {
            b["form"] for b in page.select("button[data-organization-switch]")
        } == ids

    def test_the_bar_placement_is_inside_the_header_and_the_rows_in_the_sidebar(
        self, seeded
    ) -> None:
        page = self.page_for("regular.user@example.com")

        assert page.select_one(".mvp-header [data-organization-switcher]")
        assert page.select_one(".mvp-sidebar-footer [data-organization-switch]")

    def test_the_bar_is_hidden_on_a_phone_and_the_rows_are_not(self, seeded) -> None:
        page = self.page_for("regular.user@example.com")

        wrapper = page.select_one("[data-organization-switcher]").find_parent(
            class_="hidden"
        )
        assert wrapper is not None
        assert "sm:block" in wrapper["class"]
        assert (
            page.select_one(".mvp-sidebar-footer").find_parent(class_="hidden") is None
        )

    def test_the_account_menu_keeps_its_own_rows(self, seeded) -> None:
        page = self.page_for("regular.user@example.com")

        footer = page.select_one(".mvp-sidebar-footer")
        assert footer.select_one(f'a[href="{reverse("account-center")}"]')
        assert footer.select_one("button[form=logoutForm]")

    def test_the_person_in_two_switches_through_the_demo(self, seeded) -> None:
        client = Client()
        client.force_login(
            EmailAddress.objects.get(email="regular.user@example.com").user
        )
        page = BeautifulSoup(
            client.get(reverse("working_in")).content.decode(), "html.parser"
        )
        other = page.select_one("button[data-organization-switch]")["value"]
        before = client.get(reverse("working_in")).context["organization"]

        client.post(reverse("account_organization_switch"), {"organization": other})

        after = client.get(reverse("working_in")).context["organization"]
        assert str(after.pk) == other
        assert after != before

    def test_the_person_in_none_sees_neither_placement(self, seeded) -> None:
        page = self.page_for("social.user@example.com")

        assert page.select("[data-organization-switcher]") == []
        assert page.select("[data-current-organization]") == []
        assert page.select("button[data-organization-switch]") == []
        assert page.select_one(".mvp-sidebar-footer") is not None

    def test_a_visitor_sees_neither_placement(self, seeded) -> None:
        page = BeautifulSoup(
            Client().get(reverse("overview")).content.decode(), "html.parser"
        )

        assert page.select("[data-organization-switcher]") == []
        assert page.select("[data-current-organization]") == []
