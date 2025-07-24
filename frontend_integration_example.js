/**
 * Frontend Integration Example for Document Management API
 * 
 * This shows how to integrate the new API endpoints into your existing
 * PDF processing workflow.
 */

// ============================================================================
// 1. Updated PDF Upload Flow
// ============================================================================

/**
 * After your existing PDF processing creates blockInfoArray,
 * call this function to store it in the backend
 */
async function storeProcessedBlocks(blockInfoArray, filename, title) {
    try {
        const response = await fetch('/api/store-blocks/', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')  // Add CSRF token if needed
            },
            credentials: 'include',
            body: JSON.stringify({
                blocks: blockInfoArray,  // Your processed BlockInfo array
                filename: filename,
                title: title || filename.replace('.pdf', '')
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const docInfo = await response.json();
        console.log('Document stored:', docInfo);
        
        return docInfo;
    } catch (error) {
        console.error('Error storing processed blocks:', error);
        throw error;
    }
}

/**
 * Your updated PDF upload handler
 */
async function handlePdfUpload(file) {
    try {
        // 1. Your existing PDF processing logic
        console.log('Processing PDF...');
        const blockInfoArray = await yourExistingPdfProcessingFunction(file);
        
        // 2. NEW: Store the processed blocks in backend
        const docInfo = await storeProcessedBlocks(
            blockInfoArray, 
            file.name,
            file.name.replace('.pdf', '')
        );
        
        // 3. Navigate to workspace with the document ID
        navigate('/workspace', { 
            state: { 
                documentId: docInfo.document_id,
                sourceHash: docInfo.source_hash 
            } 
        });
        
    } catch (error) {
        console.error('PDF upload failed:', error);
        // Handle error (show toast, etc.)
    }
}

// ============================================================================
// 2. Document Dashboard Integration
// ============================================================================

/**
 * Load user's documents for dashboard
 */
async function loadUserDocuments() {
    try {
        const response = await fetch('/api/documents/', {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const documents = await response.json();
        return documents;
    } catch (error) {
        console.error('Error loading documents:', error);
        return [];
    }
}

/**
 * Create new blank document
 */
async function createNewDocument(title = 'Untitled Document') {
    try {
        const response = await fetch('/api/documents/create/', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            credentials: 'include',
            body: JSON.stringify({ title })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const docInfo = await response.json();
        return docInfo;
    } catch (error) {
        console.error('Error creating document:', error);
        throw error;
    }
}

// ============================================================================
// 3. Workspace Integration
// ============================================================================

/**
 * Load document information for workspace
 */
async function loadDocumentForWorkspace(documentId) {
    try {
        const response = await fetch(`/api/documents/${documentId}/`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const docData = await response.json();
        
        // docData contains:
        // - document_id: for identification
        // - title: document title
        // - yjs_document_id: for WebSocket connection
        // - source_content: { hash_id, blocks, filename } or null
        // - created_at, updated_at: timestamps
        
        return docData;
    } catch (error) {
        console.error('Error loading document:', error);
        throw error;
    }
}

/**
 * Initialize workspace with document data
 */
async function initializeWorkspace(documentId) {
    try {
        // 1. Load document info
        const docData = await loadDocumentForWorkspace(documentId);
        
        // 2. Set up source editor (if document has source content)
        if (docData.source_content) {
            setupSourceEditor(docData.source_content.blocks);
        }
        
        // 3. Set up collaborative target editor
        await setupCollaborativeEditor(docData.yjs_document_id);
        
        // 4. Update UI with document info
        updateWorkspaceUI(docData);
        
    } catch (error) {
        console.error('Error initializing workspace:', error);
        // Handle error (redirect to dashboard, show error message, etc.)
    }
}

// ============================================================================
// 4. Yjs Collaborative Editor Integration
// ============================================================================

/**
 * Set up Yjs collaborative editor
 */
async function setupCollaborativeEditor(yjsDocumentId) {
    try {
        // 1. Connect to WebSocket
        const wsUrl = `ws://127.0.0.1:8000/ws/yjs/${yjsDocumentId}/`;
        const websocket = new WebSocket(wsUrl);
        
        // 2. Set up Yjs document
        const ydoc = new Y.Doc();
        const ytext = ydoc.getText('content');
        
        // 3. Set up WebSocket provider
        const wsProvider = new WebsocketProvider(wsUrl, yjsDocumentId, ydoc);
        
        // 4. Set up your editor (e.g., Slate, Quill, etc.)
        const editor = setupYourEditor(ytext);
        
        // 5. Set up periodic state saving (optional, WebSocket handles most of it)
        setInterval(async () => {
            await saveDocumentState(yjsDocumentId, ydoc);
        }, 30000); // Save every 30 seconds
        
        return { ydoc, wsProvider, editor };
    } catch (error) {
        console.error('Error setting up collaborative editor:', error);
        throw error;
    }
}

/**
 * Save document state manually (optional)
 */
async function saveDocumentState(documentId, ydoc) {
    try {
        const stateVector = Y.encodeStateVector(ydoc);
        const update = Y.encodeStateAsUpdate(ydoc);
        
        const response = await fetch(`/api/documents/${documentId}/save-state/`, {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            credentials: 'include',
            body: JSON.stringify({
                state_vector: btoa(String.fromCharCode(...stateVector)),
                update_data: btoa(String.fromCharCode(...update))
            })
        });
        
        if (!response.ok) {
            console.warn('Failed to save document state');
        }
    } catch (error) {
        console.error('Error saving document state:', error);
    }
}

// ============================================================================
// 5. Utility Functions
// ============================================================================

/**
 * Get CSRF token from cookies
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

/**
 * Example usage in your components
 */

// Dashboard component
const Dashboard = () => {
    const [documents, setDocuments] = useState([]);
    
    useEffect(() => {
        loadUserDocuments().then(setDocuments);
    }, []);
    
    const handleCreateDocument = async () => {
        const docInfo = await createNewDocument();
        navigate('/workspace', { state: { documentId: docInfo.document_id } });
    };
    
    // ... rest of your dashboard component
};

// Workspace component
const Workspace = () => {
    const { documentId } = useLocation().state;
    const [docData, setDocData] = useState(null);
    
    useEffect(() => {
        if (documentId) {
            initializeWorkspace(documentId).then(setDocData);
        }
    }, [documentId]);
    
    // ... rest of your workspace component
};

// ============================================================================
// 6. Integration Summary
// ============================================================================

/**
 * REQUIRED CHANGES to your existing code:
 * 
 * 1. Update PDF upload handler:
 *    - After processing PDF → BlockInfo array, call storeProcessedBlocks()
 *    - Navigate to workspace with returned document_id
 * 
 * 2. Update workspace initialization:
 *    - Call loadDocumentForWorkspace(documentId) to get document data
 *    - Use source_content.blocks for source editor
 *    - Use yjs_document_id for WebSocket connection
 * 
 * 3. Update dashboard:
 *    - Call loadUserDocuments() to get user's document list
 *    - Call createNewDocument() for new blank documents
 * 
 * 4. WebSocket connection:
 *    - Use ws://127.0.0.1:8000/ws/yjs/{yjs_document_id}/
 *    - Same as before, but use yjs_document_id from API response
 */