import json
import asyncio
import base64
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from .models import Document, DocumentState

# Set up logging for WebSocket debugging
logger = logging.getLogger('yjs_websocket')

# --- Yjs sync message construction helper ---
def make_sync_step1_message(state_vector: bytes) -> bytes:
    """
    Construct a Yjs sync step 1 message from a state vector.
    Yjs sync step 1 message format:
    [0x01][varUint state_vector_length][state_vector]
    For small state vectors (<128 bytes), varUint is a single byte.
    """
    msg = bytearray()
    msg.append(0x01)  # sync step 1 message type
    # Write varUint for state_vector length (supporting up to 2^32-1)
    length = len(state_vector)
    while True:
        to_write = length & 0x7F
        length >>= 7
        if length:
            msg.append(to_write | 0x80)
        else:
            msg.append(to_write)
            break
    msg.extend(state_vector)
    return bytes(msg)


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
            # Validate incoming binary message size first
            if len(bytes_data) > 10 * 1024 * 1024:  # 10MB limit
                logger.error(f"Received oversized binary message from {self.user_id}: {len(bytes_data)} bytes")
                return
            
            if not self.is_valid_yjs_message(bytes_data):
                logger.warning(f"Received invalid Yjs binary message from {self.user_id}: {len(bytes_data)} bytes")
                return
            
            # Determine message type based on first byte
            message_type = self.get_yjs_message_type(bytes_data)
            logger.debug(f"Received {message_type} from {self.user_id}: {len(bytes_data)} bytes")
            
            if message_type == 'awareness':
                # Safely relay awareness using base64 to avoid binary corruption in Redis
                try:
                    awareness_b64 = base64.b64encode(bytes_data).decode('ascii')
                except Exception as e:
                    logger.error(f"Failed to base64-encode awareness message: {e}")
                    return

                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'binary_awareness_update_b64',
                        'data_b64': awareness_b64,
                        'sender_channel': self.channel_name,
                    }
                )
            else:
                # Handle Yjs document updates (sync messages, updates)
                try:
                    update_b64 = base64.b64encode(bytes_data).decode('ascii')
                except Exception as e:
                    logger.error(f"Failed to base64-encode yjs update: {e}")
                    return
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'yjs_update_b64',
                        'update_b64': update_b64,
                        'sender_channel': self.channel_name,
                    }
                )
                
                # Do not persist raw WS updates; frontend /save-state provides a safe full-state snapshot.
            
        elif text_data is not None:
            # Handle JSON messages (awareness updates, sync requests, etc.)
            try:
                data = json.loads(text_data)
                message_type = data.get('type', 'unknown')
                
                if message_type == 'awareness':
                    # Forward JSON awareness updates as-is (size-checked below)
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
            update_data = event['update']
            
            # Validate message before sending
            if self.is_valid_yjs_message(update_data):
                logger.debug(f"Sending Yjs update: {len(update_data)} bytes")
                await self.send(bytes_data=update_data)
            else:
                logger.warning(f"Invalid Yjs update message, skipping: {len(update_data) if update_data else 0} bytes")

    async def yjs_update_b64(self, event):
        """
        Send base64-encoded Yjs update to WebSocket (decoded to bytes).
        This avoids binary corruption through Redis.
        """
        if event['sender_channel'] != self.channel_name:
            update_b64 = event.get('update_b64', '')
            if not update_b64:
                return
            try:
                update_data = base64.b64decode(update_b64, validate=True)
            except Exception as e:
                logger.error(f"Failed to decode yjs update base64: {e}")
                return

            if self.is_valid_yjs_message(update_data):
                logger.debug(f"Sending Yjs update: {len(update_data)} bytes")
                await self.send(bytes_data=update_data)
            else:
                logger.warning(f"Invalid Yjs update message, skipping: {len(update_data) if update_data else 0} bytes")
    
    async def awareness_update(self, event):
        """
        Send JSON awareness update to WebSocket.
        """
        # Don't send the update back to the sender
        if event['sender_channel'] != self.channel_name:
            # Validate JSON awareness data size
            json_data = json.dumps(event['data'])
            if len(json_data) > 100 * 1024:  # 100KB limit for JSON awareness
                logger.error(f"JSON awareness data too large: {len(json_data)} bytes")
                return
            
            logger.debug(f"Sending JSON awareness update: {len(json_data)} bytes")
            await self.send(text_data=json_data)
    
    async def binary_awareness_update(self, event):
        """
        Send binary awareness update to WebSocket.
        """
        # Don't send the update back to the sender
        if event['sender_channel'] != self.channel_name:
            awareness_data = event['data']
            
            # Validate binary awareness data size
            if len(awareness_data) > 100 * 1024:  # 100KB limit for binary awareness
                logger.error(f"Binary awareness data too large: {len(awareness_data)} bytes")
                return
            
            logger.debug(f"Sending binary awareness update: {len(awareness_data)} bytes")
            await self.send(bytes_data=awareness_data)

    async def binary_awareness_update_b64(self, event):
        """
        Send base64-encoded awareness update to WebSocket (decoded to bytes).
        This avoids binary corruption through Redis.
        """
        if event['sender_channel'] != self.channel_name:
            data_b64 = event.get('data_b64', '')
            if not data_b64:
                return
            try:
                awareness_data = base64.b64decode(data_b64, validate=True)
            except Exception as e:
                logger.error(f"Failed to decode awareness base64: {e}")
                return

            if len(awareness_data) > 100 * 1024:
                logger.error(f"Binary awareness data too large: {len(awareness_data)} bytes")
                return

            await self.send(bytes_data=awareness_data)
    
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
    
    def get_yjs_message_type(self, message_data):
        """
        Determine Yjs message type from binary data.
        
        Yjs message types (first byte):
        0x00: Sync message (step 1, 2, or update)
        0x01: Sync step 1 
        0x02: Sync step 2
        0x03: Awareness message
        0x04-0xFF: Document updates and other messages
        """
        if not message_data or len(message_data) == 0:
            return 'unknown'
        
        first_byte = message_data[0]
        
        if first_byte == 0x03:
            return 'awareness'
        elif first_byte in [0x00, 0x01, 0x02]:
            return 'sync'
        else:
            return 'update'
    
    def is_valid_yjs_message(self, message_data):
        """
        Validate Yjs binary message format.
        Basic validation to prevent corrupted messages.
        """
        if not message_data:
            return False
        
        if not isinstance(message_data, (bytes, bytearray)):
            logger.warning(f"Message is not bytes: {type(message_data)}")
            return False
        
        # Check message size (reasonable limits)
        if len(message_data) == 0:
            logger.warning("Empty message")
            return False
        
        # Awareness messages should be small (< 100KB typically)
        message_type = self.get_yjs_message_type(message_data)
        if message_type == 'awareness' and len(message_data) > 100 * 1024:  # 100KB limit for awareness
            logger.error(f"Awareness message too large: {len(message_data)} bytes")
            return False
        
        # Document updates can be larger but still reasonable
        if len(message_data) > 50 * 1024 * 1024:  # 50MB limit for document updates
            logger.warning(f"Message too large: {len(message_data)} bytes")
            return False
        
        # Basic Yjs message format validation
        try:
            first_byte = message_data[0] if len(message_data) > 0 else None
            
            # Valid Yjs message types typically have first byte < 20
            if first_byte is not None and first_byte < 20:
                return True
            
            logger.debug(f"Suspicious first byte: {first_byte}")
            return True  # Allow for now, but log
            
        except Exception as e:
            logger.warning(f"Error validating message: {e}")
            return False
    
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
            if doc_state and doc_state.state_vector:
                # Construct sync step 1 message
                sync_msg = make_sync_step1_message(doc_state.state_vector)
                print('sync_msg', sync_msg)
                await self.send(bytes_data=sync_msg)
                logger.info(f"Sent Yjs sync step 1 message for document {self.document_id}")
            else:
                logger.info(f"No initial state for document {self.document_id}")
        except Exception as e:
            logger.error(f"Error sending initial state: {e}")
    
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
