"""Routes for the organisation pages, included by a project that wants them."""

from django.urls import path

from mvp_accounts.organizations.views import (
    ChangeMemberRoleView,
    CreateOrganizationView,
    DeleteOrganizationView,
    HandoverView,
    InvitationView,
    InviteView,
    LeaveOrganizationView,
    OrganizationsView,
    OrganizationView,
    RemindView,
    RemoveMemberView,
    RenameOrganizationView,
    SwitchOrganizationView,
)

urlpatterns = [
    path("", OrganizationsView.as_view(), name="account_organizations"),
    path(
        "create/", CreateOrganizationView.as_view(), name="account_organization_create"
    ),
    path(
        "switch/",
        SwitchOrganizationView.as_view(),
        name="account_organization_switch",
    ),
    path(
        "invitations/<uuid:guid>/",
        InvitationView.as_view(),
        name="account_organization_invitation",
    ),
    path("<int:pk>/", OrganizationView.as_view(), name="account_organization"),
    path("<int:pk>/invite/", InviteView.as_view(), name="account_organization_invite"),
    path(
        "<int:pk>/invitations/<int:invitation_pk>/remind/",
        RemindView.as_view(),
        name="account_organization_remind",
    ),
    path(
        "<int:pk>/members/<int:user_pk>/role/",
        ChangeMemberRoleView.as_view(),
        name="account_organization_member_role",
    ),
    path(
        "<int:pk>/members/<int:user_pk>/remove/",
        RemoveMemberView.as_view(),
        name="account_organization_member_remove",
    ),
    path(
        "<int:pk>/rename/",
        RenameOrganizationView.as_view(),
        name="account_organization_rename",
    ),
    path(
        "<int:pk>/leave/",
        LeaveOrganizationView.as_view(),
        name="account_organization_leave",
    ),
    path(
        "<int:pk>/handover/",
        HandoverView.as_view(),
        name="account_organization_handover",
    ),
    path(
        "<int:pk>/delete/",
        DeleteOrganizationView.as_view(),
        name="account_organization_delete",
    ),
]
