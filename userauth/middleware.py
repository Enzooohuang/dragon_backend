from django.http import JsonResponse
from django.urls import resolve
from django.conf import settings
import json

class CookieAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip authentication check for certain endpoints
        if self.should_skip_auth(request):
            return self.get_response(request)

        # Check if user is authenticated
        if not request.user.is_authenticated:
            # If API endpoint requires auth, return JSON error
            if request.path.startswith('/userauth-api/') and self.requires_auth(request):
                return JsonResponse(
                    {'error': 'Authentication required'}, 
                    status=401
                )

        response = self.get_response(request)
        return response

    def should_skip_auth(self, request):
        # Allow access to auth endpoints
        public_endpoints = [
            '/userauth-api/signup/',
            '/userauth-api/email-login/',
            '/userauth-api/check-session/',
            '/userauth-api/google-auth/',
            '/userauth-api/auth/',
            '/admin/',
            '/api/',
            '/pdf-converter-api/',
        ]
        
        return any(request.path.startswith(endpoint) for endpoint in public_endpoints)

    def requires_auth(self, request):
        # Endpoints that require authentication
        auth_required_endpoints = [
            '/userauth-api/logout/',
            '/userauth-api/check-auth/',
        ]
        
        return any(request.path.startswith(endpoint) for endpoint in auth_required_endpoints)