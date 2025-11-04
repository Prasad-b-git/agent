document.addEventListener('DOMContentLoaded', function() {
    const chatMessages = document.getElementById('chatMessages');
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const connectBtn = document.getElementById('connectBtn');
    const serverSelect = document.getElementById('serverSelect');
    const connectionStatus = document.getElementById('connectionStatus');
    
    let isConnected = false;
    
    // Load available servers
    loadServers();
    
    // Event listeners
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
    
    connectBtn.addEventListener('click', toggleConnection);
    
    function loadServers() {
        fetch('/mcp/api/servers', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.servers) {
                serverSelect.innerHTML = '<option value="">Select MCP Server...</option>';
                data.servers.forEach(server => {
                    const option = document.createElement('option');
                    option.value = server.id;
                    option.textContent = server.name;
                    serverSelect.appendChild(option);
                });
            }
        })
        .catch(error => {
            console.error('Error loading servers:', error);
        });
    }
    
    function toggleConnection() {
        if (!isConnected) {
            if (!serverSelect.value) {
                alert('Please select a server first');
                return;
            }
            connect();
        } else {
            disconnect();
        }
    }
    
    function connect() {
        // Simulate connection
        isConnected = true;
        connectionStatus.textContent = 'Connected';
        connectionStatus.className = 'text-success';
        connectBtn.textContent = 'Disconnect';
        connectBtn.className = 'btn btn-danger w-100';
        messageInput.disabled = false;
        sendBtn.disabled = false;
        
        addMessage('Connected to MCP server. You can now start chatting!', 'system');
    }
    
    function disconnect() {
        isConnected = false;
        connectionStatus.textContent = 'Disconnected';
        connectionStatus.className = 'text-muted';
        connectBtn.textContent = 'Connect';
        connectBtn.className = 'btn btn-primary w-100';
        messageInput.disabled = true;
        sendBtn.disabled = true;
        
        addMessage('Disconnected from MCP server.', 'system');
    }
    
    function sendMessage() {
        const message = messageInput.value.trim();
        if (!message || !isConnected) return;
        
        // Add user message to chat
        addMessage(message, 'user');
        messageInput.value = '';
        
        // Send message to backend
        fetch('/mcp/api/chat/process', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.response) {
                addMessage(data.response, 'assistant');
            } else if (data.error) {
                addMessage('Error: ' + data.error, 'error');
            }
        })
        .catch(error => {
            console.error('Error sending message:', error);
            addMessage('Error: Failed to send message', 'error');
        });
    }
    
    function addMessage(text, role) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role} mb-2`;
        
        let bgClass = '';
        let textClass = '';
        
        switch(role) {
            case 'user':
                bgClass = 'bg-primary text-white';
                messageDiv.style.marginLeft = 'auto';
                messageDiv.style.maxWidth = '70%';
                break;
            case 'assistant':
                bgClass = 'bg-light';
                messageDiv.style.maxWidth = '70%';
                break;
            case 'system':
                bgClass = 'bg-info text-white text-center';
                messageDiv.style.fontSize = '0.9em';
                break;
            case 'error':
                bgClass = 'bg-danger text-white';
                break;
        }
        
        messageDiv.className += ` p-2 rounded ${bgClass}`;
        messageDiv.textContent = text;
        
        // Clear welcome message if it exists
        const welcomeMessage = document.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
});