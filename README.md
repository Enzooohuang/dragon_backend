To activate a virtual environment in Python, navigate to the directory where your virtual environment is located and run one of the following commands, depending on your operating system:

### Activating the Virtual Environment

#### On macOS/Linux:

```bash
source ./venv/bin/activate
```

Replace `your_venv_name` with the name of your virtual environment.

Once activated, you'll see the environment's name in your terminal prompt, indicating you're working within it.

### Common Django Commands

Here are some essential Django commands to help you manage a Django project:

1. **Start a New Project**:

   ```bash
   django-admin startproject project_name
   ```

2. **Start a New App**:

   ```bash
   python manage.py startapp app_name
   ```

3. **Run the Development Server**:

   ```bash
   python manage.py runserver
   ```

4. **Make Migrations (prepare database migrations)**:

   ```bash
   python manage.py makemigrations
   ```

5. **Apply Migrations**:

   ```bash
   python manage.py migrate
   ```

6. **Create a Superuser (for accessing the admin interface)**:

   ```bash
   python manage.py createsuperuser
   ```

7. **Open the Django Shell**:

   ```bash
   python manage.py shell
   ```

8. **Clear Database Records (flush)**:

   ```bash
   python manage.py flush
   ```

   This deletes all data from the database, keeping the tables and structure.

9. **Check for Errors (run server checks)**:

   ```bash
   python manage.py check
   ```

10. **Collect Static Files (for deployment)**:
    ```bash
    python manage.py collectstatic
    ```

These commands cover the basics of setting up and managing a Django project, running the server, managing the database, and more.

## WebSocket Support (Yjs Collaborative Editing)

This project includes WebSocket support for real-time collaborative document editing using Yjs.

### Prerequisites

Make sure Redis is installed and running:

```bash
# Install Redis (macOS)
brew install redis

# Start Redis service
brew services start redis

# Test Redis connection
redis-cli ping
```

### Running the Server

#### For Full Functionality (HTTP + WebSocket):

```bash
# Install dependencies
pip install -r requirements.txt

# Run with ASGI support using Daphne
daphne -b 127.0.0.1 -p 8000 dragon.asgi:application
```

#### For HTTP Only (no WebSocket support):

```bash
# Standard Django development server
python manage.py runserver 127.0.0.1:8000
```

### WebSocket Endpoints

- **WebSocket URL**: `ws://127.0.0.1:8000/ws/yjs/<document_id>/`
- **HTTP API**: `http://127.0.0.1:8000/`

### Frontend Integration

```javascript
// Connect to a specific document
const documentId = 'your-document-id';
const wsUrl = `ws://127.0.0.1:8000/ws/yjs/${documentId}/`;

const socket = new WebSocket(wsUrl);

// Handle connection
socket.onopen = () => {
    console.log('Connected to Yjs WebSocket');
};

// Handle Yjs updates
socket.onmessage = (event) => {
    if (event.data instanceof Blob) {
        // Binary Yjs document update
        handleYjsUpdate(event.data);
    } else {
        // JSON message (awareness, sync, etc.)
        const data = JSON.parse(event.data);
        handleJsonMessage(data);
    }
};

// Send Yjs binary update
socket.send(yjsBinaryUpdate);

// Send awareness update
socket.send(JSON.stringify({
    type: 'awareness',
    clientId: 'client-123',
    user: { name: 'User', cursor: { line: 1, col: 10 } }
}));
```

### Authentication

The WebSocket consumer supports both authenticated and anonymous users:

- **Authenticated users**: User ID is extracted from the session
- **Anonymous users**: Assigned 'anonymous' as user ID

### Testing WebSocket Connection

Use the included test files:

```bash
# Python WebSocket test
python test_websocket.py

# Or open in browser for HTML test
open debug_websocket.html
```

### Architecture

- **Django Channels**: Handles WebSocket connections
- **Redis**: Message broker for real-time communication
- **ASGI**: Supports both HTTP and WebSocket on the same port
- **Room-based**: Each document gets its own communication room
