from rest_framework.authentication import SessionAuthentication

class CsrfExemptSessionAuthentication(SessionAuthentication):
    """
    SessionAuthentication that doesn't enforce CSRF for API endpoints
    """
    def enforce_csrf(self, request):
        return  # Don't enforce CSRF