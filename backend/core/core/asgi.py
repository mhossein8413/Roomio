"""ASGI config for the Roomio project, supporting HTTP and WebSockets."""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

from django.core.asgi import get_asgi_application

# Initialize Django before importing consumers or routing modules.
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator

from chat.authentication import StudentJWTQueryStringAuthMiddleware
from chat.routing import websocket_urlpatterns

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": AllowedHostsOriginValidator(
            StudentJWTQueryStringAuthMiddleware(
                URLRouter(websocket_urlpatterns)
            )
        ),
    }
)
