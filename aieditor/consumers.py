import json
import asyncio
import base64
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from .models import Document, DocumentState


class YjsConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for Yjs collaborative document editing.
    Handles real-time synchronization of document updates between clients.
    """
    
    async def connect(self):
        """
        Accept WebSocket connection and join document room.
        """
        self.document_id = self.scope['url_route']['kwargs']['document_id']
        self.room_group_name = f'yjs_document_{self.document_id}'
        
        # Get user from scope
        user = self.scope.get('user', AnonymousUser())
        self.user = user
        
        if isinstance(user, AnonymousUser):
            self.user_id = 'anonymous'
        else:
            self.user_id = str(user.id)
        
        # Check document access permissions
        has_access = await self.has_document_access(user, self.document_id)
        if not has_access:
            await self.close(code=4003)  # Forbidden
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        # Accept WebSocket connection
        await self.accept()
        
        # Send initial document state if available
        await self.send_initial_state()
        
        print(f"User {self.user_id} connected to document {self.document_id}")
    
    async def disconnect(self, close_code):
        """
        Leave room group when WebSocket disconnects.
        """
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        
        print(f"User {self.user_id} disconnected from document {self.document_id}")
    
    async def receive(self, text_data=None, bytes_data=None):
        """
        Receive message from WebSocket and broadcast to room group.
        Handles both text (JSON) and binary (Yjs update) data.
        """
        if bytes_data is not None:
            # Handle Yjs binary updates (most common case)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'yjs_update',
                    'update': bytes_data,
                    'sender_channel': self.channel_name,  # Don't send back to sender
                }
            )
            
            # Optionally save document state periodically
            await self.save_document_state_async(bytes_data)
            
        elif text_data is not None:
            # Handle JSON messages (awareness updates, sync requests, etc.)
            try:
                data = json.loads(text_data)
                message_type = data.get('type', 'unknown')
                
                if message_type == 'awareness':
                    # Handle awareness updates (cursor positions, user info, etc.)
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'awareness_update',
                            'data': data,
                            'sender_channel': self.channel_name,
                        }
                    )
                elif message_type == 'sync_request':
                    # Handle sync requests from new clients
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'sync_request',
                            'data': data,
                            'sender_channel': self.channel_name,
                        }
                    )
                elif message_type == 'save_state':
                    # Handle explicit state save requests
                    state_data = data.get('state_data')
                    if state_data:
                        await self.save_document_state_from_json(state_data)
                else:
                    # Handle other message types
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'yjs_message',
                            'data': data,
                            'sender_channel': self.channel_name,
                        }
                    )
            except json.JSONDecodeError:
                print(f"Invalid JSON received from {self.user_id}")
    
    async def yjs_update(self, event):
        """
        Send Yjs binary update to WebSocket.
        """
        # Don't send the update back to the sender
        if event['sender_channel'] != self.channel_name:
            await self.send(bytes_data=event['update'])
    
    async def awareness_update(self, event):
        """
        Send awareness update to WebSocket.
        """
        # Don't send the update back to the sender
        if event['sender_channel'] != self.channel_name:
            await self.send(text_data=json.dumps(event['data']))
    
    async def sync_request(self, event):
        """
        Handle sync request from new client.
        """
        # Don't send the request back to the sender
        if event['sender_channel'] != self.channel_name:
            await self.send(text_data=json.dumps(event['data']))
    
    async def yjs_message(self, event):
        """
        Send general Yjs message to WebSocket.
        """
        # Don't send the message back to the sender
        if event['sender_channel'] != self.channel_name:
            await self.send(text_data=json.dumps(event['data']))
    
    # Database access methods
    @database_sync_to_async
    def has_document_access(self, user, document_id):
        """Check if user can access document"""
        try:
            document = Document.objects.get(id=document_id)
            return document.can_user_access(user)
        except Document.DoesNotExist:
            return False
    
    async def send_initial_state(self):
        """Send initial document state to newly connected client"""
        try:
            doc_state = await self.get_document_state()
            if doc_state:
                # Send state vector if available
                if doc_state.state_vector:
                    await self.send(bytes_data=doc_state.state_vector)
                
                # Send update data if available
                if doc_state.update_data:
                    await self.send(bytes_data=doc_state.update_data)
        except Exception as e:
            print(f"Error sending initial state: {e}")
    
    @database_sync_to_async
    def get_document_state(self):
        """Get document state from database"""
        try:
            document = Document.objects.get(id=self.document_id)
            doc_state, created = DocumentState.objects.get_or_create(document=document)
            return doc_state
        except Document.DoesNotExist:
            return None
    
    async def save_document_state_async(self, update_data):
        """Save document state from binary update"""
        try:
            await self.save_document_update(update_data)
        except Exception as e:
            print(f"Error saving document state: {e}")
    
    @database_sync_to_async
    def save_document_update(self, update_data):
        """Save Yjs update data to database"""
        try:
            document = Document.objects.get(id=self.document_id)
            if document.can_user_edit(self.user):
                doc_state, created = DocumentState.objects.get_or_create(document=document)
                doc_state.update_data = update_data
                doc_state.save()
        except Document.DoesNotExist:
            pass
    
    async def save_document_state_from_json(self, state_data):
        """Save document state from JSON message"""
        try:
            await self.save_state_data(state_data)
        except Exception as e:
            print(f"Error saving state from JSON: {e}")
    
    @database_sync_to_async
    def save_state_data(self, state_data):
        """Save state data from JSON format"""
        try:
            document = Document.objects.get(id=self.document_id)
            if document.can_user_edit(self.user):
                doc_state, created = DocumentState.objects.get_or_create(document=document)
                
                # Update state from base64 data
                if 'state_vector' in state_data:
                    doc_state.set_state_vector_b64(state_data['state_vector'])
                
                if 'update_data' in state_data:
                    doc_state.set_update_data_b64(state_data['update_data'])
                
                doc_state.save()
        except Document.DoesNotExist:
            pass


class YjsDocumentConsumer(AsyncWebsocketConsumer):
    """
    Enhanced Yjs consumer with document persistence.
    You can extend this to save document states to database.
    """
    
    async def connect(self):
        """
        Connect with document state loading.
        """
        self.document_id = self.scope['url_route']['kwargs']['document_id']
        self.room_group_name = f'yjs_document_{self.document_id}'
        
        user = self.scope.get('user', AnonymousUser())
        self.user_id = 'anonymous' if isinstance(user, AnonymousUser) else str(user.id)
        
        # Load document state from database (optional)
        # document_state = await self.load_document_state()
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send initial document state to client (optional)
        # if document_state:
        #     await self.send(bytes_data=document_state)
        
        print(f"User {self.user_id} connected to persistent document {self.document_id}")
    
    async def disconnect(self, close_code):
        """
        Disconnect with document state saving.
        """
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        
        # Optionally trigger document state save
        # await self.save_document_state()
        
        print(f"User {self.user_id} disconnected from persistent document {self.document_id}")
    
    # ... rest of the methods same as YjsConsumer
    
    @database_sync_to_async
    def load_document_state(self):
        """
        Load document state from database.
        Implement this based on your document storage needs.
        """
        # Example:
        # try:
        #     document = YjsDocument.objects.get(id=self.document_id)
        #     return document.state
        # except YjsDocument.DoesNotExist:
        #     return None
        pass
    
    @database_sync_to_async
    def save_document_state(self):
        """
        Save document state to database.
        Implement this based on your document storage needs.
        """
        # Example:
        # YjsDocument.objects.update_or_create(
        #     id=self.document_id,
        #     defaults={'state': current_state, 'updated_at': timezone.now()}
        # )
        pass