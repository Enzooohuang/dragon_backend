from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
import json
from openai import OpenAI
import os
from .models import SourceContent, Document, DocumentState

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

@csrf_exempt
def get_ai_response(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

    try:
        data = json.loads(request.body)
        api_message = data.get('message', {})
        question = api_message.get('message', '')
        editing_blocks = api_message.get('editingBlocks', [])
        source_blocks = api_message.get('sourceBlocks', [])


        # Prepare the messages for OpenAI
        messages = [
            {"role": "system", "content": "You are a helpful assistant that edits and improves text based on given context."}
        ]

        # Construct the improved prompt
        prompt = f"""
        You are a highly skilled editor and assistant. Your task is to edit or rewrite the provided text to improve clarity, accuracy, and coherence while aligning with the user's request. Use the context provided to guide your edits, and ensure that the final output is concise, precise, and suitable for replacing the original text seamlessly.

        Here's how you should approach the task:
        1. Refer to the **user's request** to understand the intent behind the edit.
        2. Use the **editing text** as the base for your edits. If possible, directly modify it to address the request and improve its quality.
        3. Use the **context** from the source text as a reference to ensure the edits align with the broader context and intent. Incorporate relevant details when necessary.

        Here is the request: {question}

        ### Text to Edit
        """

        # Add editing blocks first
        for block in editing_blocks:
            if block.get('type') == 'image':
                messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image that I am editing:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": block.get('image'),
                                }
                            }
                        ]
                        })
            else:
                prompt += f"{block.get('content', '')}\n"

        prompt += "\n### Reference Context\n"

        # Add source blocks separately
        for block in source_blocks:
            if block.get('type') == 'image':
                messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image that I am referring to:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": block.get('image'),
                                }
                            }
                        ]
                        })
            else:
                prompt += f"{block.get('content', '')}\n"

        prompt += """

        ### Guidelines for Your Response, please follow these guidelines strictly:
        - Keep the response concise and focused.
        - If editing text is provided, modify it directly. Minimize introducing new content unless the request explicitly requires it.
        - If no editing text is provided, create a concise draft based on the request and context.
        - Format the response using Markdown (e.g., use `#` for headings, `**` for emphasis, and `-` for bullet points if absolutely necessary).
        - Avoid breaking the response into unnecessary paragraphs or headings unless the request specifies otherwise.
        - Don't repeat the question in the answer
        - Don't use bold or italic text
        - Don't add an h1 title to the answer
        - Use line breaks (\n\n) between paragraphs if needed
        - Avoid bullet points unless absolutely necessary
        - Always ensure the output is well-structured and can replace the original text seamlessly.

        Respond with the final edited version of the text that fulfills the request and aligns with the provided context.
        """

        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.5,
                max_tokens=2000,
            )

            ai_response = response.choices[0].message.content

            return JsonResponse({
                "ai_response": ai_response,
            })

        except Exception as e:
            print(f"OpenAI API error: {str(e)}")  # For debugging
            return JsonResponse({
                "error": f"OpenAI API error: {str(e)}"
            }, status=500)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def get_chat_response(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

    try:
        data = json.loads(request.body)
        api_message = data.get('message', {})
        message = api_message.get('message', '')
        context_blocks = api_message.get('contextBlocks', [])

        messages = [
            {"role": "system", "content": "You are a helpful assistant that provides detailed, comprehensive answers. When appropriate, break down complex topics into clear, well-structured explanations with multiple paragraphs."}
        ]

        # Structure the content
        prompt = f"""
        Please answer this question: {message}

        """

        # Only add context section if there are context blocks
        if context_blocks:
            prompt += "\nHere is the relevant context to help you answer:\n\n### Context Information\n"
            
            # Add context blocks
            for block in context_blocks:
                if block.get('type') == 'image':
                    messages.append({
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "This is the image that I am referring to:"},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": block.get('image'),
                                    }
                                }
                            ]
                            })
                else:
                    prompt += f"{block.get('content', '')}\n"

        prompt += """

        ### Guidelines for Your Response, please follow these guidelines strictly:
        - Provide a comprehensive, detailed answer that thoroughly explains the topic
        - Break down complex information into multiple paragraphs for better readability
        - Format the response in markdown (use # for h1, ## for h2, ### for h3)
        - Use subheadings when appropriate to organize long responses
        - Don't repeat the question in the answer
        - Don't use bold or italic text
        - Don't add an h1 title to the answer
        - Use line breaks between paragraphs
        - Feel free to provide examples, analogies, or additional context when helpful
        - If relevant, explain underlying concepts or principles
        - If the context doesn't contain enough information, provide a detailed answer based on your knowledge
        - Aim to be educational and informative while maintaining clarity

        Please provide your detailed answer now.
        """

        # Add the text prompt first
        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.3,
                max_tokens=1000,
            )

            ai_response = response.choices[0].message.content

            return JsonResponse({
                "ai_response": ai_response,
            })

        except Exception as e:
            print(f"OpenAI API error: {str(e)}")  # For debugging
            return JsonResponse({
                "error": f"OpenAI API error: {str(e)}"
            }, status=500)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ============================================================================
# Document Management API Endpoints
# ============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def store_processed_blocks(request):
    """
    Store BlockInfo array after your existing PDF processing is complete
    
    Expected:
    {
        'blocks': [...],  # Array of BlockInfo objects (already processed by your system)
        'filename': 'document.pdf',
        'title': 'Document Title'  # Optional, defaults to filename without extension
    }
    
    Response:
    {
        'document_id': '47574a990dafa280',
        'source_hash': '1a2b3c4d...',
        'title': 'Document Title'
    }
    """
    try:
        blocks_data = request.data.get('blocks', [])
        filename = request.data.get('filename', 'untitled.pdf')
        title = request.data.get('title', filename.replace('.pdf', ''))
        
        if not blocks_data:
            return Response({'error': 'Blocks array is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create source content with hash-based deduplication
        source_content, _ = SourceContent.create_from_blocks(
            blocks=blocks_data,
            filename=filename
        )
        
        # Generate document ID and create document
        document_id = Document.generate_document_id(request.user.id)
        document = Document.objects.create(
            id=document_id,
            title=title,
            source_hash=source_content,
            owner=request.user
        )
        
        # Create initial Yjs state
        DocumentState.objects.create(document=document)
        
        return Response({
            'document_id': document.id,
            'source_hash': source_content.hash_id,
            'title': document.title
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_documents(request):
    """
    Get user's document list for dashboard
    
    Response:
    [
        {
            'id': '47574a990dafa280',
            'title': 'Research Paper',
            'has_source': true,
            'source_filename': 'paper.pdf',
            'updated_at': '2024-01-15T10:30:00Z',
            'is_owner': true
        }
    ]
    """
    try:
        # Get documents owned by user or shared with user
        owned_docs = Document.objects.filter(owner=request.user)
        shared_docs = Document.objects.filter(collaborators=request.user)
        
        # Combine and deduplicate
        if owned_docs.exists() and shared_docs.exists():
            all_documents = owned_docs.union(shared_docs).order_by('-updated_at')
        elif owned_docs.exists():
            all_documents = owned_docs.order_by('-updated_at')
        elif shared_docs.exists():
            all_documents = shared_docs.order_by('-updated_at')
        else:
            all_documents = []
        
        documents_data = []
        for doc in all_documents:
            documents_data.append({
                'id': doc.id,
                'title': doc.title,
                'has_source': doc.has_source,
                'source_filename': doc.source_filename,
                'updated_at': doc.updated_at.isoformat(),
                'is_owner': doc.owner == request.user
            })
        
        return Response(documents_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_document_info(request, document_id):
    """
    Get document information for workspace loading
    
    Response:
    {
        'document_id': '47574a990dafa280',
        'title': 'Research Paper',
        'source_content': {
            'hash_id': '1a2b3c4d...',
            'blocks': [...],  # BlockInfo array for SourceEditor
            'filename': 'paper.pdf'
        },
        'created_at': '2024-01-15T10:30:00Z',
        'updated_at': '2024-01-15T10:30:00Z'
    }
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check access permissions
        if not document.can_user_access(request.user):
            return Response({'error': 'Access denied'}, status=status.HTTP_403_FORBIDDEN)
        
        response_data = {
            'document_id': document.id,
            'title': document.title,
            'created_at': document.created_at.isoformat(),
            'updated_at': document.updated_at.isoformat()
        }
        
        # Add source content if available
        if document.source_hash:
            response_data['source_content'] = {
                'hash_id': document.source_hash.hash_id,
                'blocks': document.source_hash.blocks_json,
                'filename': document.source_hash.original_filename
            }
        else:
            response_data['source_content'] = None
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_new_document(request):
    """
    Create new blank document
    
    Expected:
    {'title': 'Document Title'}
    
    Response:
    {
        'document_id': '47574a990dafa280',
        'title': 'Document Title'
    }
    """
    try:
        title = request.data.get('title', 'Untitled Document')
        
        # Generate document ID and create document
        document_id = Document.generate_document_id(request.user.id)
        document = Document.objects.create(
            id=document_id,
            title=title,
            owner=request.user
        )
        
        # Create initial Yjs state
        DocumentState.objects.create(document=document)
        
        return Response({
            'document_id': document.id,
            'title': document.title
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============================================================================
# Yjs State Management API Endpoints
# ============================================================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_document_state(request, document_id):
    """
    Get Yjs document state for initialization
    
    Response:
    {
        'document_id': '47574a990dafa280',
        'state_vector': 'base64_encoded_binary_data',  # or null if new
        'update_data': 'base64_encoded_binary_data',   # or null if new
        'last_sync': '2024-01-15T10:30:00Z'
    }
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check access permissions
        if not document.can_user_access(request.user):
            return Response({'error': 'Access denied'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get or create document state
        doc_state, _ = DocumentState.objects.get_or_create(document=document)
        
        return Response({
            'document_id': document.id,
            'state_vector': doc_state.get_state_vector_b64(),
            'update_data': doc_state.get_update_data_b64(),
            'last_sync': doc_state.last_sync.isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_document_state(request, document_id):
    """
    Save Yjs document state (called by WebSocket server or periodic frontend saves)
    
    Expected:
    {
        'state_vector': 'base64_encoded_binary_data',
        'update_data': 'base64_encoded_binary_data'
    }
    
    Response:
    {'success': true}
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check edit permissions
        if not document.can_user_edit(request.user):
            return Response({'error': 'Edit permission denied'}, status=status.HTTP_403_FORBIDDEN)
                
        # Get or create document state
        doc_state, _ = DocumentState.objects.get_or_create(document=document)
        
        # Update state with base64 data
        state_vector_b64 = request.data.get('state_vector')
        update_data_b64 = request.data.get('update_data')

        if state_vector_b64:
            doc_state.set_state_vector_b64(state_vector_b64)
        
        if update_data_b64:
            doc_state.set_update_data_b64(update_data_b64)
        
        doc_state.save()
        
        return Response({'success': True}, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def clear_document_state(request, document_id):
    """
    Clear corrupted Yjs document state for recovery purposes
    
    This endpoint is called when the frontend detects corrupted Yjs state data
    (invalid base64, wrong size, etc.) to prevent future loading issues.
    After clearing, the document will start with empty collaborative state.
    
    Expected Request:
    POST /api/documents/{document_id}/clear-state/
    (No request body required)
    
    Response:
    {
        'success': true,
        'message': 'Document state cleared successfully',
        'document_id': '47574a990dafa280'
    }
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check edit permissions - user must be able to edit the document
        if not document.can_user_edit(request.user):
            return Response({'error': 'Edit permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get or create document state
        doc_state, _ = DocumentState.objects.get_or_create(document=document)
        
        # Clear the corrupted state data
        doc_state.state_vector = None
        doc_state.update_data = None
        doc_state.save()
        
        return Response({
            'success': True,
            'message': 'Document state cleared successfully',
            'document_id': document.id
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_document_title(request, document_id):
    """
    Update document title when user edits the TITLE block
    
    Expected Request:
    {
        "title": "New Document Title"
    }
    
    Response:
    {
        "success": true,
        "title": "New Document Title",
        "updated_at": "2024-01-15T10:30:00Z"
    }
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check if user has write access
        if not document.can_user_edit(request.user):
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get new title from request
        new_title = request.data.get('title', '').strip()
        
        # Validate title
        if not new_title:
            return Response({'error': 'Title cannot be empty'}, status=status.HTTP_400_BAD_REQUEST)
        
        if len(new_title) > 255:
            return Response({'error': 'Title too long (max 255 characters)'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Update document title
        document.title = new_title
        document.save(update_fields=['title', 'updated_at'])
        
        return Response({
            'success': True,
            'title': document.title,
            'updated_at': document.updated_at.isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_document(request, document_id):
    """
    Delete a document by its ID.
    
    Response:
    {
        "success": true,
        "message": "Document deleted successfully",
        "document_id": "47574a990dafa280",
        "title": "Document Title"
    }
    """
    try:
        document = get_object_or_404(Document, id=document_id)
        
        # Check if user has permission to delete the document
        if document.owner != request.user:
            return Response({
                'error': 'Permission denied. Only document owner can delete it.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Store document info for response
        deleted_document_id = document.id
        deleted_title = document.title
        
        # Delete the document (this will cascade to related objects)
        document.delete()
        
        return Response({
            'success': True,
            'message': 'Document deleted successfully',
            'document_id': deleted_document_id,
            'title': deleted_title
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


