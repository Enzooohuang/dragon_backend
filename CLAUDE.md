# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Environment Setup

### Virtual Environment & Dependencies
```bash
# Activate virtual environment
source ./venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Apply database migrations
python manage.py migrate
```

### Redis for WebSocket Support
```bash
# Install Redis (macOS)
brew install redis

# Start Redis service
brew services start redis

# Test Redis connection
redis-cli ping
```

## Common Commands

### Development Server
```bash
# Standard Django server (HTTP only, no WebSocket support)
python manage.py runserver 127.0.0.1:8000

# Full server with WebSocket support (recommended)
daphne -b 127.0.0.1 -p 8000 dragon.asgi:application
```

### Database Management
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py shell
python manage.py check
```

### Testing
```bash
python manage.py test
```

## Project Architecture

This is a Django project focused on collaborative document editing with AI features and real-time synchronization.

### Core Apps Structure
- **`aieditor/`** - Main collaborative document editing app with Yjs WebSocket support
- **`userauth/`** - Custom user authentication with Google OAuth2 integration
- **`pdfconverter/`** - PDF processing and conversion utilities
- **`dragon/`** - Main Django project configuration

### Key Technologies
- **Django Channels + Redis** - WebSocket support for real-time collaboration
- **Yjs Protocol** - Conflict-free replicated data types (CRDT) for collaborative editing
- **OAuth2 + Social Auth** - Google authentication integration
- **AI/ML Libraries** - OCR, PDF processing, and text analysis capabilities

### Database Models (aieditor/models.py)

**Document Architecture:**
- `SourceContent` - Immutable PDF/document source with hash-based deduplication
- `Document` - User documents with collaboration features and source references
- `DocumentState` - Yjs CRDT state storage for real-time collaboration
- `DocumentShare` - Fine-grained sharing permissions

**Key Features:**
- Hash-based content deduplication to avoid storing duplicate PDFs
- User ownership and collaboration permissions
- Binary Yjs state persistence for real-time editing
- Public/private document sharing

### WebSocket Implementation (aieditor/consumers.py)

**YjsConsumer Features:**
- Real-time collaborative editing using Yjs protocol
- Binary and JSON message handling
- Document access control and user authentication
- Automatic state persistence to database
- Message size validation and error handling

**WebSocket Endpoints:**
- `ws://127.0.0.1:8000/ws/yjs/<document_id>/` - Document collaboration

### Authentication System (userauth/)
- Custom user model with Google OAuth2 integration
- Session-based authentication with CSRF protection
- Frontend redirect URLs configured for development (port 3000)

## Development Notes

### ASGI Configuration
The project uses ASGI (dragon/asgi.py) to support both HTTP and WebSocket on the same port. This is essential for the collaborative editing features.

### Frontend Integration
The backend is configured to work with a frontend on `http://localhost:3000` or `http://127.0.0.1:3000`. CORS and CSRF settings are configured for cross-origin requests during development.

### Security Considerations
- OAuth2 credentials are currently in settings.py (should be moved to environment variables)
- CSRF and session cookies configured for development (less secure)
- Document access control implemented at WebSocket consumer level

### WebSocket Testing
Use provided test files:
- `debug_websocket.html` - Browser-based WebSocket testing
- Various Python test files for document operations

## Document Sharing API

### Endpoint: POST /api/documents/{document_id}/share/

Allows document owners to share documents with other users by email address.

**Request Format:**
```json
{
    "email": "user@example.com",
    "permission": "view" | "edit",
    "message": "Optional message to include in email notification"
}
```

**Key Features:**
- Email validation and user lookup
- Prevents duplicate shares (updates existing ones)
- Automatic email notifications
- Support for both registered and unregistered users
- Permission-based access control (view/edit)

**Email Configuration:**
- Development: Uses console backend (emails printed to console)
- Production: Configurable SMTP backend (update settings.py)

### Endpoint: GET /api/documents/shared-with-me/

Retrieves all documents shared with the authenticated user.

**Query Parameters:**
- `permission`: Filter by permission ('view' or 'edit')
- `search`: Search in document titles
- `sort`: Sort by 'title', 'shared_at', or 'updated_at' (default: '-shared_at')
- `owner`: Filter by owner email

**Response Format:** Array of shared document objects with owner info and permissions

## Document Management APIs

### Endpoint: GET /api/documents/owned/
Retrieves all documents owned by the authenticated user.

**Response:** Array of owned document objects with creation timestamps.

### Endpoint: GET /api/documents/shared/
Retrieves all documents where the user is a collaborator (shared via Document.collaborators).

**Response:** Array of shared document objects with owner information.

## URL Structure
- `/admin/` - Django admin interface
- `/api/` - AIEditor API endpoints
  - `/api/documents/owned/` - Get user's owned documents
  - `/api/documents/shared/` - Get documents shared via collaborators
  - `/api/documents/shared-with-me/` - Get documents shared via DocumentShare model
  - `/api/documents/{id}/share/` - Document sharing endpoint
- `/pdf-converter-api/` - PDF processing API
- `/userauth-api/` - Authentication API including OAuth flows