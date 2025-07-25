/**
 * Frontend Integration Example for Document Deletion
 * 
 * Shows how to integrate the DELETE /api/documents/{id}/ endpoint
 */

// ============================================================================
// Document Deletion Function
// ============================================================================

/**
 * Delete a document
 */
async function deleteDocument(documentId) {
    try {
        const response = await fetch(`/api/documents/${documentId}/`, {
            method: 'DELETE',
            headers: { 
                'X-CSRFToken': getCookie('csrftoken')  // Add CSRF token if needed
            },
            credentials: 'include'
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
        }

        const result = await response.json();
        console.log('Document deleted:', result);
        
        return result;
    } catch (error) {
        console.error('Error deleting document:', error);
        throw error;
    }
}

/**
 * Delete document with user confirmation
 */
async function deleteDocumentWithConfirmation(documentId, documentTitle) {
    // Ask for user confirmation
    const confirmed = window.confirm(
        `Are you sure you want to delete "${documentTitle}"?\n\n` +
        'This action cannot be undone and will permanently delete:\n' +
        '• The document and all its content\n' +
        '• All collaborative editing history\n' +
        '• All sharing permissions'
    );
    
    if (!confirmed) {
        return false;
    }
    
    try {
        const result = await deleteDocument(documentId);
        
        // Show success message
        alert(`Document "${result.title}" was deleted successfully.`);
        
        return result;
    } catch (error) {
        // Handle different error types
        if (error.message.includes('Permission denied')) {
            alert('You can only delete documents that you own.');
        } else if (error.message.includes('not found')) {
            alert('Document not found or has already been deleted.');
        } else {
            alert('Failed to delete document. Please try again.');
        }
        
        return false;
    }
}

// ============================================================================
// React Component Integration Examples
// ============================================================================

/**
 * Delete button component
 */
const DeleteDocumentButton = ({ document, onDeleted }) => {
    const [isDeleting, setIsDeleting] = useState(false);
    
    const handleDelete = async () => {
        if (isDeleting) return;
        
        setIsDeleting(true);
        
        try {
            const result = await deleteDocumentWithConfirmation(
                document.id, 
                document.title
            );
            
            if (result) {
                // Notify parent component about deletion
                onDeleted(document.id);
            }
        } finally {
            setIsDeleting(false);
        }
    };
    
    return (
        <button 
            onClick={handleDelete}
            disabled={isDeleting}
            className="delete-btn"
            title="Delete document"
        >
            {isDeleting ? 'Deleting...' : '🗑️'}
        </button>
    );
};

/**
 * Document list with delete functionality
 */
const DocumentList = () => {
    const [documents, setDocuments] = useState([]);
    
    useEffect(() => {
        loadUserDocuments().then(setDocuments);
    }, []);
    
    const handleDocumentDeleted = (deletedDocumentId) => {
        // Remove document from list
        setDocuments(prev => 
            prev.filter(doc => doc.id !== deletedDocumentId)
        );
        
        // Optionally refresh the list from server
        // loadUserDocuments().then(setDocuments);
    };
    
    return (
        <div className="document-list">
            {documents.map(document => (
                <div key={document.id} className="document-item">
                    <span className="document-title">{document.title}</span>
                    <span className="document-date">{document.updated_at}</span>
                    
                    {/* Only show delete button if user is owner */}
                    {document.is_owner && (
                        <DeleteDocumentButton 
                            document={document}
                            onDeleted={handleDocumentDeleted}
                        />
                    )}
                </div>
            ))}
        </div>
    );
};

/**
 * Document context menu with delete option
 */
const DocumentContextMenu = ({ document, onClose }) => {
    const handleDelete = async () => {
        onClose(); // Close context menu
        
        const result = await deleteDocumentWithConfirmation(
            document.id,
            document.title
        );
        
        if (result) {
            // Redirect to dashboard or refresh
            window.location.href = '/dashboard';
        }
    };
    
    return (
        <div className="context-menu">
            <button onClick={() => window.open(`/workspace/${document.id}`, '_blank')}>
                Open
            </button>
            <button onClick={() => navigator.clipboard.writeText(document.id)}>
                Copy ID
            </button>
            
            {/* Only show delete if user is owner */}
            {document.is_owner && (
                <>
                    <hr />
                    <button onClick={handleDelete} className="delete-option">
                        Delete Document
                    </button>
                </>
            )}
        </div>
    );
};

// ============================================================================
// Bulk Operations
// ============================================================================

/**
 * Delete multiple documents
 */
async function deleteMultipleDocuments(documentIds) {
    const results = [];
    const errors = [];
    
    for (const docId of documentIds) {
        try {
            const result = await deleteDocument(docId);
            results.push(result);
        } catch (error) {
            errors.push({ docId, error: error.message });
        }
    }
    
    // Show summary
    if (results.length > 0) {
        console.log(`Successfully deleted ${results.length} documents:`, results);
    }
    
    if (errors.length > 0) {
        console.error(`Failed to delete ${errors.length} documents:`, errors);
    }
    
    return { successes: results, failures: errors };
}

/**
 * Bulk delete with confirmation
 */
async function deleteBulkDocuments(documents) {
    const confirmed = window.confirm(
        `Are you sure you want to delete ${documents.length} documents?\n\n` +
        'This action cannot be undone.'
    );
    
    if (!confirmed) return false;
    
    const documentIds = documents.map(doc => doc.id);
    return await deleteMultipleDocuments(documentIds);
}

// ============================================================================
// Error Handling & Edge Cases
// ============================================================================

/**
 * Enhanced delete with proper error handling
 */
async function deleteDocumentEnhanced(documentId) {
    try {
        const result = await deleteDocument(documentId);
        
        // Success - you might want to:
        // 1. Update local state
        // 2. Show success notification
        // 3. Redirect user
        // 4. Refresh document list
        
        return { success: true, data: result };
        
    } catch (error) {
        // Handle different error scenarios
        let userMessage = 'Failed to delete document.';
        
        if (error.message.includes('Permission denied')) {
            userMessage = 'You can only delete documents you own.';
        } else if (error.message.includes('not found')) {
            userMessage = 'Document not found. It may have already been deleted.';
        } else if (error.message.includes('Failed to fetch')) {
            userMessage = 'Network error. Please check your connection and try again.';
        }
        
        return { success: false, error: userMessage };
    }
}

/**
 * Utility function to get CSRF token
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

// ============================================================================
// Usage Examples
// ============================================================================

// Simple deletion
// deleteDocument('doc-abc123').then(result => console.log('Deleted:', result));

// Deletion with confirmation
// deleteDocumentWithConfirmation('doc-abc123', 'My Document');

// Bulk deletion
// const docsToDelete = [{ id: 'doc-1', title: 'Doc 1' }, { id: 'doc-2', title: 'Doc 2' }];
// deleteBulkDocuments(docsToDelete);