#!/usr/bin/env python
"""
Debug script for the shared-with-me API to identify the internal server error.
Run with: python manage.py shell < debug_shared_api.py
"""

import os
import django
from django.test import RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
import traceback

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dragon.settings')
django.setup()

from aieditor.views import get_shared_with_me_documents

User = get_user_model()

def debug_shared_api():
    """Debug the shared-with-me API"""
    
    print("Debugging Shared-With-Me API")
    print("=" * 50)
    
    # Create test user
    test_user, created = User.objects.get_or_create(
        username='debug_user',
        defaults={'email': 'debug@example.com', 'first_name': 'Debug', 'last_name': 'User'}
    )
    print(f"Test user: {test_user.username} ({test_user.email})")
    
    # Create request factory
    factory = RequestFactory()
    
    # Test 1: Anonymous user (should get auth error)
    print("\nTest 1: Anonymous user")
    request = factory.get('/api/documents/shared-with-me/')
    request.user = AnonymousUser()
    
    try:
        response = get_shared_with_me_documents(request)
        print(f"Response status: {response.status_code}")
        print(f"Response data: {response.data}")
    except Exception as e:
        print(f"Error with anonymous user: {e}")
        traceback.print_exc()
    
    # Test 2: Authenticated user
    print("\nTest 2: Authenticated user")
    request = factory.get('/api/documents/shared-with-me/')
    request.user = test_user
    
    try:
        response = get_shared_with_me_documents(request)
        print(f"Response status: {response.status_code}")
        print(f"Response data: {response.data}")
    except Exception as e:
        print(f"Error with authenticated user: {e}")
        traceback.print_exc()
    
    # Test 3: With query parameters
    print("\nTest 3: With query parameters")
    request = factory.get('/api/documents/shared-with-me/?page=1&page_size=10')
    request.user = test_user
    
    try:
        response = get_shared_with_me_documents(request)
        print(f"Response status: {response.status_code}")
        print(f"Response data: {response.data}")
    except Exception as e:
        print(f"Error with query parameters: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_shared_api()