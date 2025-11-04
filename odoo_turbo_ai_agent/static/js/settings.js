document.addEventListener('DOMContentLoaded', function() {
    const configForm = document.getElementById('configForm');
    const dbConfigForm = document.getElementById('dbConfigForm');
    const addServerBtn = document.getElementById('addServerBtn');
    
    // Load current configuration
    loadConfiguration();
    
    // Event listeners
    configForm.addEventListener('submit', saveConfiguration);
    dbConfigForm.addEventListener('submit', saveDatabaseConfiguration);
    addServerBtn.addEventListener('click', showAddServerModal);
    
    function loadConfiguration() {
        // Load current license key from Odoo configuration
        // This would be populated from the backend
        const licenseKey = document.getElementById('licenseKey');
        // licenseKey.value = 'your-current-license-key';
    }
    
    function saveConfiguration(e) {
        e.preventDefault();
        
        const licenseKey = document.getElementById('licenseKey').value;
        
        fetch('/mcp/api/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                licenseKey: licenseKey
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                showAlert('Configuration saved successfully!', 'success');
            } else if (data.error) {
                showAlert('Error: ' + data.error, 'danger');
            }
        })
        .catch(error => {
            console.error('Error saving configuration:', error);
            showAlert('Error saving configuration', 'danger');
        });
    }
    
    function saveDatabaseConfiguration(e) {
        e.preventDefault();
        
        const formData = {
            domain_name: document.getElementById('domainName').value,
            db_host: document.getElementById('dbHost').value,
            db_name: document.getElementById('dbName').value,
            db_user: document.getElementById('dbUser').value,
            db_password: document.getElementById('dbPassword').value,
            db_port: document.getElementById('dbPort').value
        };
        
        // This would save to the MCP client configuration
        fetch('/mcp/api/db/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                showAlert('Database configuration saved successfully!', 'success');
            } else if (data.error) {
                showAlert('Error: ' + data.error, 'danger');
            }
        })
        .catch(error => {
            console.error('Error saving database configuration:', error);
            showAlert('Error saving database configuration', 'danger');
        });
    }
    
    function showAddServerModal() {
        // Create a simple modal for adding servers
        const modalHtml = `
            <div class="modal fade" id="addServerModal" tabindex="-1">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Add MCP Server</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <form id="addServerForm">
                                <div class="mb-3">
                                    <label for="serverName" class="form-label">Server Name</label>
                                    <input type="text" class="form-control" id="serverName" required>
                                </div>
                                <div class="mb-3">
                                    <label for="serverType" class="form-label">Server Type</label>
                                    <select class="form-select" id="serverType" required>
                                        <option value="stdio">STDIO</option>
                                        <option value="sse">SSE</option>
                                    </select>
                                </div>
                                <div class="mb-3">
                                    <label for="serverCommand" class="form-label">Command</label>
                                    <input type="text" class="form-control" id="serverCommand" placeholder="python server.py">
                                </div>
                                <div class="mb-3">
                                    <label for="serverArgs" class="form-label">Arguments (JSON)</label>
                                    <textarea class="form-control" id="serverArgs" rows="3" placeholder='["--port", "8080"]'></textarea>
                                </div>
                            </form>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                            <button type="button" class="btn btn-primary" onclick="saveServer()">Save Server</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Add modal to page if it doesn't exist
        if (!document.getElementById('addServerModal')) {
            document.body.insertAdjacentHTML('beforeend', modalHtml);
        }
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('addServerModal'));
        modal.show();
    }
    
    window.saveServer = function() {
        const formData = {
            name: document.getElementById('serverName').value,
            server_type: document.getElementById('serverType').value,
            command: document.getElementById('serverCommand').value,
            args: document.getElementById('serverArgs').value ? JSON.parse(document.getElementById('serverArgs').value) : []
        };
        
        fetch('/mcp/api/servers', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                showAlert('Server added successfully!', 'success');
                bootstrap.Modal.getInstance(document.getElementById('addServerModal')).hide();
                location.reload(); // Refresh the page to show new server
            } else if (data.error) {
                showAlert('Error: ' + data.error, 'danger');
            }
        })
        .catch(error => {
            console.error('Error adding server:', error);
            showAlert('Error adding server', 'danger');
        });
    };
    
    function showAlert(message, type) {
        const alertHtml = `
            <div class="alert alert-${type} alert-dismissible fade show" role="alert">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        // Add alert to top of container
        const container = document.querySelector('.container');
        container.insertAdjacentHTML('afterbegin', alertHtml);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            const alert = container.querySelector('.alert');
            if (alert) {
                alert.remove();
            }
        }, 5000);
    }
});