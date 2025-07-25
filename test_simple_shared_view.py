#!/usr/bin/env python
"""
Test a simplified version of the shared-with-me view to debug the issue.
"""

from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from aieditor.models import DocumentShare

User = get_user_model()

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def simple_shared_documents(request):
    """Simplified version of get_shared_with_me_documents for debugging"""
    try:
        print(f"User: {request.user} ({request.user.email})")
        
        # Simple query without select_related first
        shared_documents = DocumentShare.objects.filter(
            shared_with_email=request.user.email,
            is_active=True
        )
        
        print(f"Found {shared_documents.count()} shares")
        
        # Simple response
        documents_data = []
        for share in shared_documents:
            try:
                document = share.document
                owner = share.shared_by
                
                document_data = {
                    'id': document.id,
                    'title': document.title,
                    'owner_name': owner.username,
                    'owner_email': owner.email,
                    'permission': share.permission,
                    'shared_at': share.created_at.isoformat()
                }
                documents_data.append(document_data)
                
            except Exception as e:
                print(f"Error processing share {share.id}: {e}")
                continue
        
        return Response(documents_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"Error in simple_shared_documents: {e}")
        import traceback
        traceback.print_exc()
        return Response({
            'error': f'Failed to retrieve shared documents: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# Test the function directly
if __name__ == "__main__":
    from django.test import RequestFactory
    
    factory = RequestFactory()
    
    # Create test user
    test_user, created = User.objects.get_or_create(
        username='simple_test_user',
        defaults={'email': 'simple@example.com'}
    )
    
    request = factory.get('/api/documents/shared-with-me/')
    request.user = test_user
    
    print("Testing simple shared documents view...")
    response = simple_shared_documents(request)
    print(f"Response status: {response.status_code}")
    print(f"Response data: {response.data}")