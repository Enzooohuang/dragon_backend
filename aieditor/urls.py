from django.urls import path
from aieditor import views

urlpatterns = [
    # AI Assistant endpoints
    path('get-ai-response/', views.get_ai_response, name='get-ai-response'),
    path('get-chat-response/', views.get_chat_response, name='get-chat-response'),
    
    # Document Management API endpoints
    path('documents/', views.get_owned_documents, name='owned_documents'),
    path('documents/shared-with-me/', views.get_shared_documents, name='shared_with_me_documents'),
    path('documents/create/', views.create_new_document, name='create_document'),
    path('documents/<str:document_id>/', views.get_document_info, name='document_info'),
    path('store-blocks/', views.store_processed_blocks, name='store_blocks'),
    
    # Yjs State Management API endpoints
    path('documents/<str:document_id>/state/', views.get_document_state, name='document_state'),
    path('documents/<str:document_id>/save-state/', views.save_document_state, name='save_document_state'),
    path('documents/<str:document_id>/clear-state/', views.clear_document_state, name='clear_document_state'),
    path('documents/<str:document_id>/update-title/', views.update_document_title, name='update_document_title'),
    path('documents/<str:document_id>/delete/', views.delete_document, name='delete_document'),
    
    # Document Sharing API endpoints
    path('documents/<str:document_id>/share/', views.share_document, name='share_document'),
]
