"""The demo's routes without the ones that reach django-mcpz or this package's app."""

from demo.urls import assistant_urlpatterns
from demo.urls import urlpatterns as demo_urlpatterns

urlpatterns = [
    pattern for pattern in demo_urlpatterns if pattern not in assistant_urlpatterns
]

__all__ = ["urlpatterns"]
