#!/usr/bin/env python
"""
Test script to verify DocumentShare model functionality.
Run with: python manage.py shell < test_share_models.py
"""

from django.contrib.auth import get_user_model
from aieditor.models import Document, DocumentShare, SourceContent

User = get_user_model()

def test_document_share_model():
    """Test the DocumentShare model functionality"""
    
    print("Testing DocumentShare Model")
    print("=" * 50)
    
    # Create test users
    user1, created = User.objects.get_or_create(
        username='testuser1',
        defaults={'email': 'user1@example.com', 'first_name': 'Test', 'last_name': 'User1'}
    )
    if created:
        print(f"Created user: {user1.username}")
    else:
        print(f"Using existing user: {user1.username}")
    
    user2, created = User.objects.get_or_create(
        username='testuser2',
        defaults={'email': 'user2@example.com', 'first_name': 'Test', 'last_name': 'User2'}
    )
    if created:
        print(f"Created user: {user2.username}")
    else:
        print(f"Using existing user: {user2.username}")
    
    # Create test document
    document, created = Document.objects.get_or_create(
        id='test-doc-share-123',
        defaults={
            'title': 'Test Document for Sharing',
            'owner': user1
        }
    )
    if created:
        print(f"Created document: {document.title}")
    else:
        print(f"Using existing document: {document.title}")
    
    # Test DocumentShare creation
    share, created = DocumentShare.objects.get_or_create(
        document=document,
        shared_with_email='user2@example.com',
        defaults={
            'shared_by': user1,
            'shared_with_user': user2,
            'permission': 'edit',
            'message': 'Test sharing message'
        }
    )
    
    if created:
        print(f"Created share: {share}")
    else:
        print(f"Using existing share: {share}")
    
    # Test model methods and properties
    print("\nTesting model methods:")
    print(f"Document can_user_access(user2): {document.can_user_access(user2)}")
    print(f"Document can_user_edit(user2): {document.can_user_edit(user2)}")
    
    # Test share properties
    print(f"\nShare details:")
    print(f"  Document: {share.document.title}")
    print(f"  Shared by: {share.shared_by.username}")
    print(f"  Shared with email: {share.shared_with_email}")
    print(f"  Shared with user: {share.shared_with_user.username if share.shared_with_user else 'None'}")
    print(f"  Permission: {share.permission}")
    print(f"  Message: {share.message}")
    print(f"  Is active: {share.is_active}")
    print(f"  Created at: {share.created_at}")
    
    # Test unique constraint
    try:
        duplicate_share = DocumentShare.objects.create(
            document=document,
            shared_by=user1,
            shared_with_email='user2@example.com',
            shared_with_user=user2,
            permission='view',
            message='Duplicate test'
        )
        print("\nERROR: Duplicate share was created (unique constraint failed)")
    except Exception as e:
        print(f"\nGOOD: Duplicate share prevented by unique constraint: {type(e).__name__}")
    
    # Test sharing with non-existent user
    share_no_user = DocumentShare.objects.create(
        document=document,
        shared_by=user1,
        shared_with_email='nonexistent@example.com',
        permission='view',
        message='Share with non-existent user'
    )
    print(f"\nCreated share with non-existent user: {share_no_user.shared_with_email}")
    print(f"  shared_with_user is None: {share_no_user.shared_with_user is None}")
    
    print("\nAll tests completed successfully!")

if __name__ == "__main__":
    test_document_share_model()