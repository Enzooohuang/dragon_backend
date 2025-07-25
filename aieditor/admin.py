from django.contrib import admin
from .models import SourceContent, Document, DocumentState, DocumentShare


@admin.register(SourceContent)
class SourceContentAdmin(admin.ModelAdmin):
    list_display = ('hash_id', 'original_filename', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('original_filename', 'hash_id')
    readonly_fields = ('hash_id', 'created_at')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'owner', 'has_source', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at', 'is_public')
    search_fields = ('title', 'id', 'owner__username')
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('collaborators',)


@admin.register(DocumentState)
class DocumentStateAdmin(admin.ModelAdmin):
    list_display = ('document', 'last_sync', 'has_state_vector', 'has_update_data')
    list_filter = ('last_sync',)
    search_fields = ('document__title', 'document__id')
    readonly_fields = ('last_sync',)
    
    def has_state_vector(self, obj):
        return bool(obj.state_vector)
    has_state_vector.boolean = True
    has_state_vector.short_description = 'Has State Vector'
    
    def has_update_data(self, obj):
        return bool(obj.update_data)
    has_update_data.boolean = True
    has_update_data.short_description = 'Has Update Data'


@admin.register(DocumentShare)
class DocumentShareAdmin(admin.ModelAdmin):
    list_display = ('document', 'shared_with_email', 'shared_by', 'permission', 'created_at', 'is_active')
    list_filter = ('permission', 'created_at', 'is_active')
    search_fields = ('document__title', 'shared_with_email', 'shared_by__username')
    readonly_fields = ('created_at',)
