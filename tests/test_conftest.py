"""Tests for the browser-test machinery in ``tests/conftest.py``.

Getting it wrong is invisible. A guard that skips in CI turns every browser test
into a green skip, and a page that reaches the network passes on a machine that
is online and fails on one that is not.
"""

import re
import socket
import threading

import pytest
from django.db import connections
from pytest_django.live_server_helper import LiveServer

from tests import conftest
from tests.conftest import (
    OFF_THIS_MACHINE,
    RequestsInFlight,
    _should_skip_browser_tests,
    answer_request,
    keep_connections_shareable,
)
from tests.factories import InvitationFactory


class TestShouldSkipBrowserTests:
    def test_a_missing_browser_skips_locally_and_fails_in_ci(self):
        assert _should_skip_browser_tests(has_browser=False, env={}) is True
        assert (
            _should_skip_browser_tests(has_browser=False, env={"CI": "true"}) is False
        )


class FakeRoute:
    """The answers a Playwright route can give, recorded."""

    def __init__(self):
        self.answer = None
        self.body = None

    def abort(self, reason):
        self.answer = "abort"

    def fulfill(self, body, content_type, headers):
        self.answer = "fulfill"
        self.body = body


class FakeRequest:
    def __init__(self, url, method="GET"):
        self.url = url
        self.method = method


def _answer(url):
    route, external = FakeRoute(), []
    answer_request(route, FakeRequest(url), external)
    return route, external


class TestAnswerRequest:
    def test_a_request_to_any_other_host_is_refused_and_recorded(self):
        route, external = _answer("https://example.com/tracker.js")

        assert route.answer == "abort"
        assert external == ["GET https://example.com/tracker.js"]

    def test_a_request_with_a_stand_in_is_answered_from_it(self, monkeypatch):
        stand_in = (re.compile(r"https://cdn\.example/lib\.js"), b"// lib", "text/js")
        monkeypatch.setattr(conftest, "STAND_INS", (stand_in,))

        route, external = _answer("https://cdn.example/lib.js")

        assert (route.answer, route.body, external) == ("fulfill", b"// lib", [])


class TestOffThisMachine:
    def test_only_addresses_on_other_machines_match(self):
        addresses = {
            "http://localhost:8123/accounts/": False,
            "http://127.0.0.1:41233/": False,
            "http://[::1]:8000/x": False,
            "https://example.com/localhost/": True,
            "http://localhost.example.com/": True,
        }

        matched = {url: bool(OFF_THIS_MACHINE.match(url)) for url in addresses}

        assert matched == addresses


class TestRequestsInFlight:
    def test_the_count_returns_to_zero_when_every_request_has_finished(self):
        counter = RequestsInFlight()

        counter._started()
        counter._started()
        counter._finished()
        assert counter._count == 1

        counter._finished()
        counter.wait_until_idle()

    def test_a_request_that_began_before_watching_does_not_make_the_count_negative(
        self,
    ):
        counter = RequestsInFlight()

        counter._finished()

        assert counter._count == 0

    def test_waiting_for_idle_fails_while_a_request_is_unanswered(self, monkeypatch):
        counter = RequestsInFlight()
        counter._started()
        monkeypatch.setattr(conftest, "wait_until", _wait_without_sleeping)

        with pytest.raises(AssertionError, match="never reached"):
            counter.wait_until_idle()


@pytest.mark.django_db(transaction=True)
class TestLiveServerStop:
    def test_a_request_thread_that_outlives_the_server_can_still_finish(
        self, monkeypatch
    ):
        # The browser holds its connections to the server open until it closes,
        # which is after the server has stopped. The thread that answers one
        # closes the database connections when that connection ends.
        connection = connections["default"].copy()
        monkeypatch.setattr(connections, "all", lambda *args, **kwargs: [connection])
        server = LiveServer("localhost")
        before = set(threading.enumerate())
        held = socket.create_connection((server.thread.host, server.thread.port))
        held.sendall(b"GET /nothing-here/ HTTP/1.1\r\nHost: testserver\r\n\r\n")
        assert held.recv(4096).startswith(b"HTTP/1.1")
        request_threads = set(threading.enumerate()) - before

        keep_connections_shareable(server)
        server.stop()
        failures = []
        monkeypatch.setattr(threading, "excepthook", failures.append)
        held.close()
        for thread in request_threads:
            thread.join(timeout=10)

        assert request_threads
        assert not any(thread.is_alive() for thread in request_threads)
        assert failures == []


def _wait_without_sleeping(condition, timeout=5.0, interval=0.02):
    """``wait_until`` with its deadline already passed, so a test need not wait."""
    assert condition(), "the state was never reached"


class TestOrganizationRoles:
    def test_the_owner_is_the_owner_and_an_admin(self, organization_roles) -> None:
        organization, owner = organization_roles.organization, organization_roles.owner

        assert organization.is_owner(owner)
        assert organization.is_admin(owner)

    def test_the_admin_is_an_admin_and_not_the_owner(self, organization_roles) -> None:
        organization, admin = organization_roles.organization, organization_roles.admin

        assert organization.is_admin(admin)
        assert not organization.is_owner(admin)

    def test_the_member_is_only_a_member(self, organization_roles) -> None:
        organization = organization_roles.organization
        member = organization_roles.member

        assert organization.is_member(member)
        assert not organization.is_admin(member)
        assert not organization.is_owner(member)

    def test_an_invitation_names_its_inviter_and_has_no_invitee_until_accepted(
        self, organization_roles
    ) -> None:
        invitation = InvitationFactory(
            organization=organization_roles.organization,
            invited_by=organization_roles.owner,
        )

        assert invitation.invited_by == organization_roles.owner
        assert invitation.invitee is None
        assert invitation.invitee_identifier
