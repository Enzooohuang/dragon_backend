import hashlib
import json
from django.db import models
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone

User = get_user_model()


class SourceContent(models.Model):
    """Stores immutable source content from PDF processing with hash-based deduplication"""
    hash_id = models.CharField(max_length=64, primary_key=True)  # SHA-256 hash
    blocks_json = models.JSONField()  # Array of BlockInfo objects
    original_filename = models.CharField(max_length=255)
    pdf_text = models.TextField(blank=True)  # Original markdown text
    metadata = models.JSONField(default=dict)  # PDF metadata, page count, etc.
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Source Content"
        verbose_name_plural = "Source Contents"
    
    def __str__(self):
        return f"{self.original_filename} ({self.hash_id[:8]}...)"
    
    @classmethod
    def create_from_blocks(cls, blocks, filename):
        """Create source content with auto-generated hash for deduplication"""
        # Generate consistent hash from blocks data
        hash_id = cls.generate_content_hash(blocks)
        
        # Get or create - if same blocks exist, reuse
        source_content, created = cls.objects.get_or_create(
            hash_id=hash_id,
            defaults={
                'blocks_json': blocks,
                'original_filename': filename,
            }
        )
        return source_content, created
    
    @staticmethod
    def generate_content_hash(blocks_data):
        """Generate consistent hash for content deduplication"""
        content_str = json.dumps(blocks_data, sort_keys=True)
        return hashlib.sha256(content_str.encode()).hexdigest()[:16]


class Document(models.Model):
    """User's document with source reference and collaborative target"""
    id = models.CharField(max_length=255, primary_key=True)  # e.g., 'doc-user123-1642...'
    title = models.CharField(max_length=255)
    source_hash = models.ForeignKey(SourceContent, on_delete=models.SET_NULL, null=True, blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_documents')
    collaborators = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='shared_documents')
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.title} ({self.id})"
    
    @property
    def has_source(self):
        """Check if document has source content"""
        return self.source_hash is not None
    
    @property
    def source_filename(self):
        """Get source filename if available"""
        return self.source_hash.original_filename if self.source_hash else None
    
    def can_user_access(self, user):
        """Check if user has access to this document"""
        if not user.is_authenticated:
            return self.is_public
        
        return (
            self.owner == user or 
            self.collaborators.filter(id=user.id).exists() or 
            self.is_public
        )
    
    def can_user_edit(self, user):
        """Check if user can edit this document"""
        if not user.is_authenticated:
            return False
            
        return (
            self.owner == user or 
            self.collaborators.filter(id=user.id).exists()
        )
    
    @classmethod
    def generate_document_id(cls, user_id):
        """Generate unique hash-based document ID for 10M+ documents"""
        import hashlib
        import time
        import random
        
        # Create unique seed combining user_id, timestamp, and random data
        timestamp = str(time.time())
        random_data = str(random.randint(100000, 999999))
        seed_string = f"{user_id}-{timestamp}-{random_data}"
        
        # Generate SHA-256 hash and take first 16 characters for compactness
        hash_id = hashlib.sha256(seed_string.encode()).hexdigest()[:16]
        return hash_id


class DocumentState(models.Model):
    """Yjs collaborative state for target editor - stores binary Yjs data"""
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name='yjs_state')
    state_vector = models.BinaryField(null=True, blank=True)  # Yjs state vector for synchronization
    update_data = models.BinaryField(null=True, blank=True)   # Yjs document updates (CRDT data)
    last_sync = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Document State"
        verbose_name_plural = "Document States"
    
    def __str__(self):
        return f"State for {self.document.title}"
    
    def get_state_vector_b64(self):
        """Get state vector as base64 string"""
        import base64
        return base64.b64encode(self.state_vector).decode('ascii') if self.state_vector else None
    
    def get_update_data_b64(self):
        """Get update data as base64 string"""
        import base64
        return base64.b64encode(self.update_data).decode('ascii') if self.update_data else None
    
    def set_state_vector_b64(self, b64_data):
        """Set state vector from base64 string"""
        import base64
        if b64_data:
            # Ensure the base64 string is properly encoded as ASCII bytes for decoding
            if isinstance(b64_data, str):
                b64_data = b64_data.encode('ascii')
            self.state_vector = base64.b64decode(b64_data)
        else:
            self.state_vector = None
    
    def set_update_data_b64(self, b64_data):
        """Set update data from base64 string"""
        import base64
        if b64_data:
            # Ensure the base64 string is properly encoded as ASCII bytes for decoding
            if isinstance(b64_data, str):
                b64_data = b64_data.encode('ascii')
            self.update_data = base64.b64decode(b64_data)
        else:
            self.update_data = None


class DocumentShare(models.Model):
    """Track document sharing with additional metadata"""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='shares')
    shared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_shares')
    shared_with_email = models.EmailField()
    shared_with_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='received_shares')
    permission = models.CharField(
        max_length=10,
        choices=[
            ('view', 'View'),
            ('edit', 'Edit')
        ]
    )
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['document', 'shared_with_email']
        verbose_name = "Document Share"
        verbose_name_plural = "Document Shares"
    
    def __str__(self):
        return f"{self.document.title} shared with {self.shared_with_email}"
