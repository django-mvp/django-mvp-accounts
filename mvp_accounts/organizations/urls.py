"""Routes for the organisation pages, included by a project that wants them."""

from django.urls import path

from mvp_accounts.organizations.views import CreateOrganizationView, OrganizationsView

urlpatterns = [
    path("", OrganizationsView.as_view(), name="account_organizations"),
    path(
        "create/", CreateOrganizationView.as_view(), name="account_organization_create"
    ),
]
