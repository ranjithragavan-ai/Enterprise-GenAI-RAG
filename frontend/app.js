const API_BASE = 'http://localhost:3000/api';

// State
let currentUser = null;

// Helper to get auth headers
function getAuthHeaders() {
    if (!currentUser || !currentUser.token) return {};
    return { 'Authorization': `Bearer ${currentUser.token}` };
}

// DOM Elements
const screens = {
    login: document.getElementById('login-screen'),
    dashboard: document.getElementById('dashboard-screen'),
    chat: document.getElementById('chat-screen'),
    admin: document.getElementById('admin-screen')
};

// --- Navigation Logic ---
function showScreen(screenName) {
    // Hide all screens
    Object.values(screens).forEach(screen => {
        screen.classList.add('hidden');
    });
    
    // Show requested screen
    if (screens[screenName]) {
        screens[screenName].classList.remove('hidden');
    }

    // specific actions per screen
    if (screenName === 'admin') {
        fetchPdfCount();
        fetchTelemetry();
        if (typeof fetchDocumentList === 'function') {
            fetchDocumentList();
        }
    }
}

// --- Login Logic ---
const loginForm = document.getElementById('login-form');
const loginError = document.getElementById('login-error');

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    loginError.classList.add('hidden');
    const submitBtn = loginForm.querySelector('button');
    submitBtn.textContent = 'Signing in...';
    submitBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentUser = { username, role: data.role, token: data.token };
            // Update UI based on role
            const adminAction = document.getElementById('admin-action');
            if (data.role === 'admin') {
                adminAction.classList.remove('hidden');
            } else {
                adminAction.classList.add('hidden');
            }
            showScreen('dashboard');
            // Clear inputs
            loginForm.reset();
        } else {
            loginError.textContent = data.message || 'Login failed';
            loginError.classList.remove('hidden');
        }
    } catch (error) {
        loginError.textContent = 'Cannot connect to server. Ensure backend is running.';
        loginError.classList.remove('hidden');
    } finally {
        submitBtn.textContent = 'Sign In';
        submitBtn.disabled = false;
    }
});

// --- Dashboard Logic ---
document.getElementById('logout-btn').addEventListener('click', () => {
    currentUser = null;
    showScreen('login');
});

document.getElementById('open-chat-btn').addEventListener('click', () => {
    showScreen('chat');
    fetchChatHistory();
});

document.getElementById('open-admin-btn').addEventListener('click', () => {
    showScreen('admin');
});

const backBtns = document.querySelectorAll('.back-to-dashboard');
backBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        showScreen('dashboard');
    });
});

// --- Admin Logic ---
const pdfCountDisplay = document.getElementById('pdf-count');
const uploadForm = document.getElementById('upload-form');
const fileInput = document.getElementById('pdf-upload');
const uploadStatus = document.getElementById('upload-status');
const uploadBtn = document.getElementById('submit-upload-btn');
const uploadLabel = document.querySelector('.upload-text');

async function fetchPdfCount() {
    try {
        const response = await fetch(`${API_BASE}/admin/pdf-count`, {
            headers: getAuthHeaders()
        });
        const data = await response.json();
        if (data.success) {
            pdfCountDisplay.textContent = data.count;
        } else {
            pdfCountDisplay.textContent = 'Error';
        }
    } catch (error) {
        pdfCountDisplay.textContent = '-';
        console.error("Failed to fetch PDF count", error);
    }
}

async function fetchDocumentList() {
    try {
        const response = await fetch(`${API_BASE}/admin/pdfs`, {
            headers: getAuthHeaders()
        });
        const data = await response.json();
        
        const dataList = document.getElementById('document-list');
        if (dataList) {
            dataList.innerHTML = ''; // clear existing
            if (data.success && data.files) {
                data.files.forEach(file => {
                    const option = document.createElement('option');
                    option.value = file;
                    dataList.appendChild(option);
                });
            }
        }
    } catch (error) {
        console.error("Failed to fetch document list", error);
    }
}

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        uploadBtn.disabled = false;
        uploadLabel.textContent = e.target.files.length > 1 
            ? `${e.target.files.length} files selected` 
            : e.target.files[0].name;
    } else {
        uploadBtn.disabled = true;
        uploadLabel.textContent = "Choose PDF files or drag them here";
    }
});

uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!fileInput.files.length) return;

    const files = fileInput.files;
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('pdfs', files[i]);
    }

    uploadBtn.textContent = 'Uploading...';
    uploadBtn.disabled = true;
    uploadStatus.classList.add('hidden');

    try {
        const response = await fetch(`${API_BASE}/admin/upload-pdf`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            uploadStatus.textContent = 'Successfully uploaded!';
            uploadStatus.className = 'status-msg'; // success color
            uploadStatus.classList.remove('hidden');
            // Reset form
            uploadForm.reset();
            uploadLabel.textContent = "Choose PDF files or drag them here";
            uploadBtn.disabled = true;
            // Update count and list
            fetchPdfCount();
            fetchDocumentList();
        } else {
            uploadStatus.textContent = data.message || 'Upload failed';
            uploadStatus.className = 'error-msg';
            uploadStatus.classList.remove('hidden');
        }
    } catch (error) {
        uploadStatus.textContent = 'Connection error during upload';
        uploadStatus.className = 'error-msg';
        uploadStatus.classList.remove('hidden');
    } finally {
        uploadBtn.textContent = 'Upload to Knowledge Base';
        if (fileInput.files.length > 0) uploadBtn.disabled = false;
    }
});

const deleteDocBtn = document.getElementById('delete-doc-btn');
const deleteDocInput = document.getElementById('delete-doc-input');

if (deleteDocBtn && deleteDocInput) {
    deleteDocBtn.addEventListener('click', async () => {
        const fileToDelete = deleteDocInput.value.trim();
        if (!fileToDelete) {
            alert("Please select or type a document name to delete.");
            return;
        }

        const confirmDelete = confirm(`Are you sure you want to delete ${fileToDelete}?`);
        if (confirmDelete) {
            try {
                const delResponse = await fetch(`${API_BASE}/admin/pdf/${fileToDelete}`, {
                    method: 'DELETE',
                    headers: getAuthHeaders()
                });
                const delData = await delResponse.json();
                if (delData.success) {
                    alert(`Successfully deleted ${fileToDelete}`);
                    deleteDocInput.value = '';
                    fetchPdfCount();
                    fetchDocumentList();
                } else {
                    alert(`Failed to delete: ${delData.message}`);
                }
            } catch (error) {
                alert("Error deleting document.");
            }
        }
    });
}


// --- Chat Logic ---
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const chatMessages = document.getElementById('chat-messages');

function appendMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = text;
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function fetchChatHistory() {
    try {
        const response = await fetch(`${API_BASE}/chat`, {
            headers: getAuthHeaders()
        });
        const data = await response.json();
        
        if (data.success) {
            chatMessages.innerHTML = '';
            // Add default welcome message
            appendMessage('Hello! How can I help you today?', 'ai');
            
            // Append loaded history
            data.history.forEach(msg => {
                appendMessage(msg.text, msg.sender);
            });
        }
    } catch (error) {
        console.error("Failed to load chat history", error);
    }
}

chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const message = chatInput.value.trim();
    if (!message) return;

    // Show user message
    appendMessage(message, 'user');
    chatInput.value = '';
    
    const sendBtn = chatForm.querySelector('button');
    sendBtn.disabled = true;
    
    // Create an empty AI message div to stream text into
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message ai-message';
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);

    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                ...getAuthHeaders()
            },
            body: JSON.stringify({ message })
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let done = false;
        
        while (!done) {
            const { value, done: readerDone } = await reader.read();
            done = readerDone;
            if (value) {
                const chunk = decoder.decode(value, { stream: true });
                contentDiv.textContent += chunk;
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
        }
    } catch (error) {
        contentDiv.textContent += '\n\n[Error: Cannot connect to server. Ensure backend is running.]';
    } finally {
        sendBtn.disabled = false;
        chatInput.focus();
    }
});

// --- Telemetry Logic ---
const telemetryTbody = document.getElementById('telemetry-tbody');
const refreshTelemetryBtn = document.getElementById('refresh-telemetry-btn');
const traceModal = document.getElementById('trace-modal');
const closeTraceModalBtn = document.getElementById('close-trace-modal');
const traceJsonContent = document.getElementById('trace-json-content');

// Pagination State
let currentTelemetryPage = 0;
const TELEMETRY_LIMIT = 10;

async function fetchTelemetry() {
    if (!telemetryTbody) return;
    
    const usernameFilter = document.getElementById('filter-user')?.value || '';
    const routeFilter = document.getElementById('filter-route')?.value || '';
    const skip = currentTelemetryPage * TELEMETRY_LIMIT;
    
    let url = `${API_BASE}/admin/telemetry?skip=${skip}&limit=${TELEMETRY_LIMIT}`;
    if (usernameFilter) url += `&username=${encodeURIComponent(usernameFilter)}`;
    if (routeFilter) url += `&route_type=${encodeURIComponent(routeFilter)}`;

    try {
        const response = await fetch(url, { headers: getAuthHeaders() });
        const data = await response.json();
        
        telemetryTbody.innerHTML = '';
        if (data.logs.length === 0) {
            telemetryTbody.innerHTML = '<tr><td colspan="6">No telemetry data available.</td></tr>';
            document.getElementById('pagination-info').textContent = 'Showing 0-0 of 0 logs';
            document.getElementById('prev-page-btn').disabled = true;
            document.getElementById('next-page-btn').disabled = true;
            return;
        }
        
        data.logs.forEach(log => {
            const tr = document.createElement('tr');
            
            // Format timestamp
            const timeStr = log.timestamp ? new Date(log.timestamp).toLocaleString() : 'N/A';
            
            tr.innerHTML = `
                <td>${timeStr}</td>
                <td>${log.username || 'Unknown'}</td>
                <td><span class="badge ${log.routed_to ? log.routed_to.toLowerCase() : ''}">${log.routed_to || 'N/A'}</span></td>
                <td>${log.latency ? log.latency.toFixed(2) : 'N/A'}</td>
                <td>${log.trust_score ? (log.trust_score * 100).toFixed(0) + '%' : '0%'}</td>
                <td><button class="btn secondary-btn view-trace-btn" style="padding: 4px 8px; font-size: 0.8em;" data-trace='${encodeURIComponent(log.trace_data || "{}")}'>View Trace</button></td>
            `;
            telemetryTbody.appendChild(tr);
        });

        // Update Pagination Controls
        const endRecord = Math.min(skip + TELEMETRY_LIMIT, data.total_count);
        document.getElementById('pagination-info').textContent = `Showing ${skip + 1}-${endRecord} of ${data.total_count} logs`;
        document.getElementById('prev-page-btn').disabled = currentTelemetryPage === 0;
        document.getElementById('next-page-btn').disabled = endRecord >= data.total_count;

        // Attach Trace View Listeners
        document.querySelectorAll('.view-trace-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const traceDataStr = decodeURIComponent(e.target.getAttribute('data-trace'));
                try {
                    const parsed = JSON.parse(traceDataStr);
                    traceJsonContent.textContent = JSON.stringify(parsed, null, 2);
                } catch (err) {
                    traceJsonContent.textContent = traceDataStr; // Fallback
                }
                traceModal.classList.remove('hidden');
            });
        });

    } catch (error) {
        telemetryTbody.innerHTML = '<tr><td colspan="6">Error loading telemetry data.</td></tr>';
        console.error("Telemetry fetch error:", error);
    }
}

// Event Listeners for Pagination & Filtering
document.getElementById('apply-filters-btn')?.addEventListener('click', () => {
    currentTelemetryPage = 0; // reset to first page
    fetchTelemetry();
});

document.getElementById('prev-page-btn')?.addEventListener('click', () => {
    if (currentTelemetryPage > 0) {
        currentTelemetryPage--;
        fetchTelemetry();
    }
});

document.getElementById('next-page-btn')?.addEventListener('click', () => {
    currentTelemetryPage++;
    fetchTelemetry();
});

if (refreshTelemetryBtn) {
    refreshTelemetryBtn.addEventListener('click', () => {
        currentTelemetryPage = 0;
        fetchTelemetry();
    });
}

// Modal closing
closeTraceModalBtn?.addEventListener('click', () => {
    traceModal.classList.add('hidden');
});
traceModal?.addEventListener('click', (e) => {
    if (e.target === traceModal) {
        traceModal.classList.add('hidden');
    }
});

