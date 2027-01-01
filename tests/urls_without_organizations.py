"""The demo's routes without the organisation pages, for a project without them."""

from demo.urls import organization_urlpatterns
from demo.urls import urlpatterns as demo_urlpatterns

urlpatterns = [
    pattern for pattern in demo_urlpatterns if pattern not in organization_urlpatterns
]

__all__ = ["urlpatterns"]
