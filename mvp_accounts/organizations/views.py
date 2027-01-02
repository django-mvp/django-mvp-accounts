"""The organisation pages.

Only a project that routes ``mvp_accounts.organizations.urls`` ever imports this
module, which is why it may import django-organizations where little else in the
package may.
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import (
    Case,
    Count,
    Exists,
    OuterRef,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.http import HttpRequest, HttpResponse
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.generic import FormView
from mvp.views import MVPTemplateView
from mvp.views.base import PageMixin
from organizations.models import Organization, OrganizationOwner, OrganizationUser

from mvp_accounts.organizations.access import may_create_organizations
from mvp_accounts.organizations.forms import OrganizationForm


@method_decorator(never_cache, name="dispatch")
class OrganizationsView(LoginRequiredMixin, MVPTemplateView):
    """List the organisations the signed-in person belongs to."""

    template_name = "mvp_accounts/organizations/list.html"
    page_title = _("Organisations")
    page_lead = _("The groups you belong to, and the part you play in each.")

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the Account Center."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations")},
        ]

    def get_organizations(self) -> QuerySet:
        """Return the person's active organisations, by name, with their role in each.

        Each organisation carries ``member_count`` and ``role``, which is
        ``owner``, ``admin`` or ``member``, so the page needs one query however
        many organisations the person belongs to.

        Returns:
            The organisations the signed-in person belongs to that are active.
        """
        user = self.request.user
        members = OrganizationUser.objects.filter(organization=OuterRef("pk"))
        queryset: QuerySet = (
            Organization.active.get_for_user(user)
            .annotate(
                member_count=Subquery(
                    members.order_by()
                    .values("organization")
                    .annotate(total=Count("pk"))
                    .values("total")
                ),
                is_owner=Exists(
                    OrganizationOwner.objects.filter(
                        organization=OuterRef("pk"), organization_user__user=user
                    )
                ),
                is_admin=Exists(members.filter(user=user, is_admin=True)),
            )
            .annotate(
                role=Case(
                    When(is_owner=True, then=Value("owner")),
                    When(is_admin=True, then=Value("admin")),
                    default=Value("member"),
                )
            )
            .order_by("name", "pk")
        )
        return queryset

    def get_context_data(self, **kwargs):
        """Add the person's organisations, and whether they may create one."""
        return super().get_context_data(
            organizations=self.get_organizations(),
            may_create=may_create_organizations(self.request.user),
            **kwargs,
        )


class CreateOrganizationView(UserPassesTestMixin, PageMixin, FormView):
    """Ask for a name, then create the organisation with the person as its owner."""

    template_name = "mvp_accounts/organizations/create.html"
    form_class = OrganizationForm
    page_title = _("Create an organisation")

    request: HttpRequest

    def test_func(self) -> bool:
        """Say whether the host project lets the person create organisations."""
        return may_create_organizations(self.request.user)

    def get_breadcrumbs(self) -> list[dict]:
        """Lead back to the organisations page."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": _("Organisations"), "href": reverse("account_organizations")},
            {"text": _("Create")},
        ]

    def get_success_url(self) -> str:
        """Return to the organisations page."""
        return reverse("account_organizations")

    def form_valid(self, form: OrganizationForm) -> HttpResponse:
        """Create the organisation, tell the person, and move on."""
        form.create(self.request.user)
        messages.success(self.request, _("The organisation was created."))
        return super().form_valid(form)
