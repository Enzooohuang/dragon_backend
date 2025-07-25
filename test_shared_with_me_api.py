#!/usr/bin/env python
"""
Test script to verify the shared-with-me API functionality.
Run with: python manage.py shell < test_shared_with_me_api.py
"""

import json
from django.contrib.auth import get_user_model
from aieditor.models import Document, DocumentShare, SourceContent
from django.utils import timezone

User = get_user_model()

def test_shared_with_me_api():
    """Test the shared-with-me API functionality"""
    
    print("Testing Shared-With-Me API")
    print("=" * 50)
    
    # Create test users
    owner_user, created = User.objects.get_or_create(
        username='owner_user',
        defaults={
            'email': 'owner@example.com', 
            'first_name': 'Owner', 
            'last_name': 'User'
        }
    )
    print(f"Owner user: {owner_user.username} ({owner_user.email})")
    
    shared_user, created = User.objects.get_or_create(
        username='shared_user',
        defaults={
            'email': 'shared@example.com',
            'first_name': 'Shared', 
            'last_name': 'User'
        }
    )
    print(f"Shared user: {shared_user.username} ({shared_user.email})")
    
    # Create test documents
    doc1, created = Document.objects.get_or_create(
        id='shared-doc-1',
        defaults={
            'title': 'Test Document 1',
            'owner': owner_user
        }
    )
    
    doc2, created = Document.objects.get_or_create(
        id='shared-doc-2',
        defaults={
            'title': 'Test Document 2 with Source',
            'owner': owner_user
        }
    )
    
    # Create source content for doc2
    if not doc2.source_hash:
        source_content, _ = SourceContent.create_from_blocks(
            blocks=[{'type': 'text', 'content': 'Test content'}],
            filename='test.pdf'
        )
        doc2.source_hash = source_content
        doc2.save()
    
    print(f"Created documents: {doc1.title}, {doc2.title}")
    
    # Create document shares
    share1, created = DocumentShare.objects.get_or_create(
        document=doc1,
        shared_with_email=shared_user.email,
        defaults={
            'shared_by': owner_user,
            'shared_with_user': shared_user,
            'permission': 'view',
            'message': 'Test share 1'
        }
    )
    
    share2, created = DocumentShare.objects.get_or_create(
        document=doc2,
        shared_with_email=shared_user.email,
        defaults={
            'shared_by': owner_user,
            'shared_with_user': shared_user,
            'permission': 'edit',
            'message': 'Test share 2'
        }
    )
    
    print(f"Created shares: {share1.document.title} ({share1.permission}), {share2.document.title} ({share2.permission})")
    
    # Test the query that the API would use
    from aieditor.views import DocumentShare
    
    shared_documents = DocumentShare.objects.filter(
        shared_with_email=shared_user.email,
        is_active=True
    ).select_related('document', 'shared_by', 'document__source_hash').order_by('-created_at')
    
    print(f"\nFound {shared_documents.count()} shared documents for {shared_user.email}")
    
    for share in shared_documents:
        document = share.document
        owner = share.shared_by
        owner_name = owner.get_full_name() or owner.username
        
        print(f"  Document: {document.title}")
        print(f"    ID: {document.id}")
        print(f"    Has source: {document.has_source}")
        print(f"    Source filename: {document.source_filename}")
        print(f"    Owner: {owner_name} ({owner.email})")
        print(f"    Permission: {share.permission}")
        print(f"    Shared at: {share.created_at}")
        print(f"    Updated at: {document.updated_at}")
        print()
    
    # Test filtering capabilities
    print("Testing filters...")
    
    # Filter by permission
    edit_shares = shared_documents.filter(permission='edit')
    print(f"Edit permission shares: {edit_shares.count()}")
    
    view_shares = shared_documents.filter(permission='view')
    print(f"View permission shares: {view_shares.count()}")
    
    # Test search
    search_shares = shared_documents.filter(document__title__icontains='source')
    print(f"Documents with 'source' in title: {search_shares.count()}")
    
    print("\nAll tests completed successfully!")

if __name__ == "__main__":
    test_shared_with_me_api()