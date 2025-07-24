"""
ASGI config for dragon project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.urls import path, re_path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dragon.settings")

# Import Django ASGI application early to ensure the Django app is loaded
# before importing consumer modules
django_asgi_app = get_asgi_application()

# Import WebSocket consumers
from aieditor.consumers import YjsConsumer

websocket_urlpatterns = [
    # Handle various URL patterns for Yjs WebSocket connections
    re_path(r'ws/yjs/(?P<document_id>[^/]+)/[^/]*/?$', YjsConsumer.as_asgi()),  # Handle duplicate document_id
    re_path(r'ws/yjs/(?P<document_id>[^/]+)/?$', YjsConsumer.as_asgi()),        # Standard pattern
]

application = ProtocolTypeRouter({
    "http": django_asgi_app,  # Your existing Django API
    "websocket": AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})
