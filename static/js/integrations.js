/**
 * integrations.js - Handling integrations UI interactions
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the page
    initIntegrationsPage();
    
    // Setup event listeners
    setupEventListeners();
});

function initIntegrationsPage() {
    // Load webhooks from API
    loadWebhooks();
    
    // Load ticket settings
    loadTicketSettings();
    
    // Load templates
    loadTemplates();
    
    // Initialize Feather icons
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

function setupEventListeners() {
    // N8N setup form submission
    const n8nSetupForm = document.getElementById('n8nSetupForm');
    if (n8nSetupForm) {
        n8nSetupForm.addEventListener('submit', handleN8nSetupSubmit);
    }
    
    // Ticket settings form submission
    const ticketSettingsForm = document.getElementById('ticketSettingsForm');
    if (ticketSettingsForm) {
        ticketSettingsForm.addEventListener('submit', handleTicketSettingsSubmit);
    }
    
    // Ticket format and counter input change events for live preview
    const ticketFormat = document.getElementById('ticketFormat');
    const ticketCounter = document.getElementById('ticketCounter');
    if (ticketFormat && ticketCounter) {
        ticketFormat.addEventListener('input', updateTicketExample);
        ticketCounter.addEventListener('input', updateTicketExample);
    }
    
    // Add webhook form submission
    const saveWebhookBtn = document.getElementById('saveWebhookBtn');
    if (saveWebhookBtn) {
        saveWebhookBtn.addEventListener('click', handleWebhookSave);
    }
    
    // Test webhook form submission
    const testWebhookForm = document.getElementById('testWebhookForm');
    if (testWebhookForm) {
        testWebhookForm.addEventListener('submit', handleTestWebhook);
    }
    
    // Refresh webhooks button
    const refreshWebhooksBtn = document.getElementById('refreshWebhooksBtn');
    if (refreshWebhooksBtn) {
        refreshWebhooksBtn.addEventListener('click', loadWebhooks);
    }
    
    // Authentication toggle in N8N form
    const useAuthenticationCheckbox = document.getElementById('useAuthentication');
    if (useAuthenticationCheckbox) {
        useAuthenticationCheckbox.addEventListener('change', function() {
            const authOptions = document.getElementById('authenticationOptions');
            authOptions.classList.toggle('d-none', !this.checked);
        });
    }
    
    // Auth type radio buttons in N8N form
    const authTypeRadios = document.querySelectorAll('input[name="authType"]');
    authTypeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            const bearerOptions = document.getElementById('bearerAuthOptions');
            const apiKeyOptions = document.getElementById('apiKeyAuthOptions');
            
            if (this.value === 'bearer') {
                bearerOptions.classList.remove('d-none');
                apiKeyOptions.classList.add('d-none');
            } else if (this.value === 'api_key') {
                bearerOptions.classList.add('d-none');
                apiKeyOptions.classList.remove('d-none');
            }
        });
    });
    
    // Authentication toggle in webhook form
    const webhookUseAuthCheckbox = document.getElementById('webhookUseAuth');
    if (webhookUseAuthCheckbox) {
        webhookUseAuthCheckbox.addEventListener('change', function() {
            const authOptions = document.getElementById('webhookAuthOptions');
            authOptions.classList.toggle('d-none', !this.checked);
        });
    }
    
    // Auth type radio buttons in webhook form
    const webhookAuthTypeRadios = document.querySelectorAll('input[name="webhookAuthType"]');
    webhookAuthTypeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            const bearerOptions = document.getElementById('webhookBearerAuthOptions');
            const apiKeyOptions = document.getElementById('webhookApiKeyAuthOptions');
            
            if (this.value === 'bearer') {
                bearerOptions.classList.remove('d-none');
                apiKeyOptions.classList.add('d-none');
            } else if (this.value === 'api_key') {
                bearerOptions.classList.add('d-none');
                apiKeyOptions.classList.remove('d-none');
            }
        });
    });
    
    // Filters toggle in webhook form
    const webhookUseFiltersCheckbox = document.getElementById('webhookUseFilters');
    if (webhookUseFiltersCheckbox) {
        webhookUseFiltersCheckbox.addEventListener('change', function() {
            const filterOptions = document.getElementById('webhookFilterOptions');
            filterOptions.classList.toggle('d-none', !this.checked);
        });
    }
}

function loadWebhooks() {
    // Show loading indicator
    const webhooksTable = document.getElementById('webhooksTable');
    if (webhooksTable) {
        const tbody = webhooksTable.querySelector('tbody');
        tbody.innerHTML = '<tr><td colspan="5" class="text-center">טוען אינטגרציות...</td></tr>';
    }
    
    // Fetch webhooks from API
    fetch('/api/integration/webhooks')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' && data.webhooks) {
                renderWebhooks(data.webhooks);
            } else {
                showError('Failed to load webhooks: ' + (data.message || 'Unknown error'));
            }
        })
        .catch(error => {
            console.error('Error loading webhooks:', error);
            showError('Failed to load webhooks: ' + error.message);
        });
}

function renderWebhooks(webhooks) {
    const webhooksTable = document.getElementById('webhooksTable');
    if (!webhooksTable) return;
    
    const tbody = webhooksTable.querySelector('tbody');
    tbody.innerHTML = '';
    
    const webhookIds = Object.keys(webhooks);
    if (webhookIds.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center">לא הוגדרו אינטגרציות</td></tr>';
        return;
    }
    
    // Render each webhook
    webhookIds.forEach(id => {
        const webhook = webhooks[id];
        const tr = document.createElement('tr');
        
        // Status column
        const statusTd = document.createElement('td');
        const statusBadge = document.createElement('span');
        statusBadge.className = `badge bg-${webhook.enabled ? 'success' : 'secondary'}`;
        statusBadge.textContent = webhook.enabled ? 'פעיל' : 'מושבת';
        statusTd.appendChild(statusBadge);
        tr.appendChild(statusTd);
        
        // Name column
        const nameTd = document.createElement('td');
        nameTd.textContent = webhook.name || id;
        tr.appendChild(nameTd);
        
        // URL column
        const urlTd = document.createElement('td');
        const urlText = document.createElement('code');
        urlText.className = 'small';
        const displayUrl = webhook.url.length > 30 ? 
            webhook.url.substring(0, 27) + '...' : webhook.url;
        urlText.textContent = displayUrl;
        urlText.title = webhook.url;
        urlTd.appendChild(urlText);
        tr.appendChild(urlTd);
        
        // Events column
        const eventsTd = document.createElement('td');
        if (webhook.events && webhook.events.length) {
            const eventMap = {
                'message_received': 'קבלת הודעה',
                'message_sent': 'שליחת הודעה',
                'message_analyzed': 'ניתוח הודעה'
            };
            
            webhook.events.forEach(event => {
                const eventBadge = document.createElement('span');
                eventBadge.className = 'badge bg-info me-1';
                eventBadge.textContent = eventMap[event] || event;
                eventsTd.appendChild(eventBadge);
            });
        } else {
            eventsTd.textContent = '-';
        }
        tr.appendChild(eventsTd);
        
        // Actions column
        const actionsTd = document.createElement('td');
        
        // Edit button
        const editBtn = document.createElement('button');
        editBtn.className = 'btn btn-sm btn-outline-primary me-1';
        editBtn.title = 'ערוך';
        editBtn.innerHTML = '<i data-feather="edit-2" style="width: 16px; height: 16px;"></i>';
        editBtn.addEventListener('click', () => editWebhook(id, webhook));
        actionsTd.appendChild(editBtn);
        
        // Delete button
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'btn btn-sm btn-outline-danger';
        deleteBtn.title = 'מחק';
        deleteBtn.innerHTML = '<i data-feather="trash-2" style="width: 16px; height: 16px;"></i>';
        deleteBtn.addEventListener('click', () => deleteWebhook(id, webhook.name));
        actionsTd.appendChild(deleteBtn);
        
        tr.appendChild(actionsTd);
        
        tbody.appendChild(tr);
    });
    
    // Reinitialize Feather icons
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

function handleN8nSetupSubmit(event) {
    event.preventDefault();
    
    // Get form values
    const webhookUrl = document.getElementById('n8nWebhookUrl').value;
    
    // Get selected events
    const events = [];
    if (document.getElementById('eventMessageReceived').checked) events.push('message_received');
    if (document.getElementById('eventMessageSent').checked) events.push('message_sent');
    if (document.getElementById('eventMessageAnalyzed').checked) events.push('message_analyzed');
    
    // Authentication information
    let authType = null;
    let authToken = null;
    let authParamName = null;
    let authLocation = null;
    
    if (document.getElementById('useAuthentication').checked) {
        authType = document.querySelector('input[name="authType"]:checked').value;
        
        if (authType === 'bearer') {
            authToken = document.getElementById('bearerToken').value;
        } else if (authType === 'api_key') {
            authToken = document.getElementById('apiKeyValue').value;
            authParamName = document.getElementById('apiKeyName').value;
            authLocation = document.querySelector('input[name="apiKeyLocation"]:checked').value;
        }
    }
    
    // Prepare request data
    const requestData = {
        webhook_url: webhookUrl,
        events: events
    };
    
    if (authType) {
        requestData.auth_type = authType;
        requestData.auth_token = authToken;
        
        if (authType === 'api_key') {
            requestData.auth_param_name = authParamName;
            requestData.auth_location = authLocation;
        }
    }
    
    // Make API request
    fetch('/api/integration/n8n/setup', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showAlert('האינטגרציה עם N8N הוגדרה בהצלחה!', 'success');
            loadWebhooks();
        } else {
            showAlert('שגיאה בהגדרת האינטגרציה: ' + (data.message || 'שגיאה לא ידועה'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error setting up N8N integration:', error);
        showAlert('שגיאה בהגדרת האינטגרציה: ' + error.message, 'danger');
    });
}

function handleWebhookSave() {
    // Get form values
    const webhookId = document.getElementById('webhookId').value;
    const webhookName = document.getElementById('webhookName').value;
    const webhookUrl = document.getElementById('webhookUrl').value;
    const enabled = document.getElementById('webhookEnabled').checked;
    
    // Validate required fields
    if (!webhookId || !webhookName || !webhookUrl) {
        showAlert('יש למלא את כל השדות החובה', 'warning');
        return;
    }
    
    // Get selected events
    const events = [];
    if (document.getElementById('webhookEventReceived').checked) events.push('message_received');
    if (document.getElementById('webhookEventSent').checked) events.push('message_sent');
    if (document.getElementById('webhookEventAnalyzed').checked) events.push('message_analyzed');
    
    // Authentication information
    let authType = null;
    let authToken = null;
    let authParamName = null;
    let authLocation = null;
    
    if (document.getElementById('webhookUseAuth').checked) {
        authType = document.querySelector('input[name="webhookAuthType"]:checked').value;
        
        if (authType === 'bearer') {
            authToken = document.getElementById('webhookBearerToken').value;
        } else if (authType === 'api_key') {
            authToken = document.getElementById('webhookApiKeyValue').value;
            authParamName = document.getElementById('webhookApiKeyName').value;
            authLocation = document.querySelector('input[name="webhookApiKeyLocation"]:checked').value;
        }
    }
    
    // Filter rules
    let filterRules = {};
    
    if (document.getElementById('webhookUseFilters').checked) {
        // Phone numbers filter
        const phoneNumbersStr = document.getElementById('webhookFilterPhoneNumbers').value;
        if (phoneNumbersStr) {
            filterRules.phone_numbers = phoneNumbersStr.split(',').map(p => p.trim()).filter(p => p);
        }
        
        // Keywords filter
        const keywordsStr = document.getElementById('webhookFilterKeywords').value;
        if (keywordsStr) {
            filterRules.contains_keywords = keywordsStr.split(',').map(k => k.trim()).filter(k => k);
        }
    }
    
    // Prepare request data
    const requestData = {
        id: webhookId,
        name: webhookName,
        url: webhookUrl,
        enabled: enabled,
        events: events
    };
    
    if (authType) {
        requestData.auth_type = authType;
        requestData.auth_token = authToken;
        
        if (authType === 'api_key') {
            requestData.auth_param_name = authParamName;
            requestData.auth_location = authLocation;
        }
    }
    
    if (Object.keys(filterRules).length > 0) {
        requestData.filter_rules = filterRules;
    }
    
    // Make API request
    fetch('/api/integration/webhooks', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showAlert('Webhook נשמר בהצלחה!', 'success');
            // Close modal
            bootstrap.Modal.getInstance(document.getElementById('addWebhookModal')).hide();
            // Reset form
            document.getElementById('addWebhookForm').reset();
            // Reload webhooks
            loadWebhooks();
        } else {
            showAlert('שגיאה בשמירת Webhook: ' + (data.message || 'שגיאה לא ידועה'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error saving webhook:', error);
        showAlert('שגיאה בשמירת Webhook: ' + error.message, 'danger');
    });
}

function editWebhook(id, webhook) {
    // Populate the form with webhook data
    document.getElementById('webhookId').value = id;
    document.getElementById('webhookName').value = webhook.name || '';
    document.getElementById('webhookUrl').value = webhook.url || '';
    document.getElementById('webhookEnabled').checked = webhook.enabled !== false;
    
    // Set events
    document.getElementById('webhookEventReceived').checked = 
        webhook.events && webhook.events.includes('message_received');
    document.getElementById('webhookEventSent').checked = 
        webhook.events && webhook.events.includes('message_sent');
    document.getElementById('webhookEventAnalyzed').checked = 
        webhook.events && webhook.events.includes('message_analyzed');
    
    // Set authentication
    const useAuth = webhook.auth_type !== null && webhook.auth_type !== undefined;
    document.getElementById('webhookUseAuth').checked = useAuth;
    document.getElementById('webhookAuthOptions').classList.toggle('d-none', !useAuth);
    
    if (useAuth) {
        if (webhook.auth_type === 'bearer') {
            document.getElementById('webhookAuthTypeBearer').checked = true;
            document.getElementById('webhookBearerAuthOptions').classList.remove('d-none');
            document.getElementById('webhookApiKeyAuthOptions').classList.add('d-none');
            document.getElementById('webhookBearerToken').value = webhook.auth_token || '';
        } else if (webhook.auth_type === 'api_key') {
            document.getElementById('webhookAuthTypeApiKey').checked = true;
            document.getElementById('webhookBearerAuthOptions').classList.add('d-none');
            document.getElementById('webhookApiKeyAuthOptions').classList.remove('d-none');
            document.getElementById('webhookApiKeyValue').value = webhook.auth_token || '';
            document.getElementById('webhookApiKeyName').value = webhook.auth_param_name || 'X-API-Key';
            
            const location = webhook.auth_location || 'header';
            document.getElementById(`webhookApiKeyLocation${location.charAt(0).toUpperCase() + location.slice(1)}`).checked = true;
        }
    }
    
    // Set filters
    const useFilters = webhook.filter_rules && Object.keys(webhook.filter_rules).length > 0;
    document.getElementById('webhookUseFilters').checked = useFilters;
    document.getElementById('webhookFilterOptions').classList.toggle('d-none', !useFilters);
    
    if (useFilters) {
        if (webhook.filter_rules.phone_numbers) {
            document.getElementById('webhookFilterPhoneNumbers').value = 
                webhook.filter_rules.phone_numbers.join(',');
        }
        
        if (webhook.filter_rules.contains_keywords) {
            document.getElementById('webhookFilterKeywords').value = 
                webhook.filter_rules.contains_keywords.join(',');
        }
    }
    
    // Show the modal
    const modal = new bootstrap.Modal(document.getElementById('addWebhookModal'));
    modal.show();
}

function deleteWebhook(id, name) {
    if (confirm(`האם אתה בטוח שברצונך למחוק את Webhook "${name || id}"?`)) {
        fetch(`/api/integration/webhooks/${id}`, {
            method: 'DELETE'
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                showAlert('Webhook נמחק בהצלחה!', 'success');
                loadWebhooks();
            } else {
                showAlert('שגיאה במחיקת Webhook: ' + (data.message || 'שגיאה לא ידועה'), 'danger');
            }
        })
        .catch(error => {
            console.error('Error deleting webhook:', error);
            showAlert('שגיאה במחיקת Webhook: ' + error.message, 'danger');
        });
    }
}

function handleTestWebhook(event) {
    event.preventDefault();
    
    // Get form values
    const eventType = document.getElementById('testEventType').value;
    const message = document.getElementById('testMessage').value;
    
    // Update status
    const testResults = document.getElementById('testResults');
    testResults.innerHTML = 'שולח בקשת בדיקה...';
    testResults.className = 'alert alert-info';
    
    // Prepare request data
    const requestData = {
        event_type: eventType,
        message: message
    };
    
    // Make API request
    fetch('/api/integration/test', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            // Format and display results
            let resultsHtml = '<strong>הבדיקה הסתיימה בהצלחה!</strong><br><br>';
            
            if (data.result.forwarded) {
                resultsHtml += '<strong>תוצאות:</strong><br>';
                let resultDetails = [];
                
                for (const webhookId in data.result.results) {
                    const webhookResult = data.result.results[webhookId];
                    if (webhookResult.success) {
                        resultDetails.push(`<span class="text-success">✓ ${webhookId}: הצלחה (${webhookResult.status_code})</span>`);
                    } else {
                        resultDetails.push(`<span class="text-danger">✗ ${webhookId}: נכשל (${webhookResult.error || 'שגיאה לא ידועה'})</span>`);
                    }
                }
                
                resultsHtml += resultDetails.join('<br>');
            } else {
                resultsHtml += 'לא נמצאו webhooks פעילים להעברת האירוע.';
            }
            
            testResults.innerHTML = resultsHtml;
            testResults.className = 'alert alert-success';
        } else {
            testResults.innerHTML = 'שגיאה בבדיקה: ' + (data.message || 'שגיאה לא ידועה');
            testResults.className = 'alert alert-danger';
        }
    })
    .catch(error => {
        console.error('Error in test webhook:', error);
        testResults.innerHTML = 'שגיאה בבדיקה: ' + error.message;
        testResults.className = 'alert alert-danger';
    });
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) return;
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    alertContainer.appendChild(alert);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        if (alert.parentNode) {
            alert.classList.remove('show');
            setTimeout(() => {
                if (alert.parentNode) {
                    alert.parentNode.removeChild(alert);
                }
            }, 150);
        }
    }, 5000);
}

function showError(message) {
    showAlert(message, 'danger');
}

function loadTicketSettings() {
    // Fetch ticket settings from API
    fetch('/api/integration/ticket')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' && data.ticket_settings) {
                // Update form fields
                const formatInput = document.getElementById('ticketFormat');
                const counterInput = document.getElementById('ticketCounter');
                const exampleElement = document.getElementById('ticketExample');
                
                if (formatInput) formatInput.value = data.ticket_settings.format;
                if (counterInput) counterInput.value = data.ticket_settings.counter;
                if (exampleElement) exampleElement.textContent = data.ticket_settings.example;
            } else {
                showError('שגיאה בטעינת הגדרות מספר פנייה: ' + (data.message || 'שגיאה לא ידועה'));
            }
        })
        .catch(error => {
            console.error('Error loading ticket settings:', error);
        });
}

function loadTemplates() {
    // Show loading indicator
    const templatesTable = document.getElementById('templatesTable');
    if (templatesTable) {
        const tbody = templatesTable.querySelector('tbody');
        tbody.innerHTML = '<tr><td colspan="4" class="text-center">טוען תבניות...</td></tr>';
    }
    
    // Fetch templates from API
    fetch('/api/integration/templates')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' && data.templates) {
                renderTemplates(data.templates);
            } else {
                showError('שגיאה בטעינת תבניות: ' + (data.message || 'שגיאה לא ידועה'));
            }
        })
        .catch(error => {
            console.error('Error loading templates:', error);
            showError('שגיאה בטעינת תבניות: ' + error.message);
        });
}

function renderTemplates(templates) {
    const templatesTable = document.getElementById('templatesTable');
    if (!templatesTable) return;
    
    const tbody = templatesTable.querySelector('tbody');
    tbody.innerHTML = '';
    
    if (templates.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center">לא נמצאו תבניות פעילות</td></tr>';
        return;
    }
    
    // Render each template
    templates.forEach(template => {
        const tr = document.createElement('tr');
        
        // ID column
        const idTd = document.createElement('td');
        idTd.textContent = template.id;
        tr.appendChild(idTd);
        
        // Name column
        const nameTd = document.createElement('td');
        nameTd.textContent = template.name;
        tr.appendChild(nameTd);
        
        // Category column
        const categoryTd = document.createElement('td');
        categoryTd.textContent = template.category || '-';
        tr.appendChild(categoryTd);
        
        // Variables column
        const variablesTd = document.createElement('td');
        if (template.variables && Array.isArray(template.variables) && template.variables.length > 0) {
            template.variables.forEach(variable => {
                const badge = document.createElement('span');
                badge.className = 'badge bg-info me-1';
                badge.textContent = variable;
                variablesTd.appendChild(badge);
            });
        } else {
            variablesTd.textContent = '-';
        }
        tr.appendChild(variablesTd);
        
        tbody.appendChild(tr);
    });
}

function updateTicketExample() {
    const format = document.getElementById('ticketFormat').value || 'SMS-{number}';
    const counter = document.getElementById('ticketCounter').value || '1000';
    const example = document.getElementById('ticketExample');
    
    if (example) {
        example.textContent = format.replace('{number}', counter);
    }
}

function handleTicketSettingsSubmit(event) {
    event.preventDefault();
    
    // Get form values
    const format = document.getElementById('ticketFormat').value;
    const counter = document.getElementById('ticketCounter').value;
    
    // Validate
    if (!format || !counter) {
        showAlert('יש למלא את כל השדות', 'warning');
        return;
    }
    
    // Prepare request data
    const requestData = {
        format: format,
        counter: counter
    };
    
    // Make API request
    fetch('/api/integration/ticket', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showAlert('הגדרות מספר פנייה נשמרו בהצלחה!', 'success');
            // Update example
            updateTicketExample();
        } else {
            showAlert('שגיאה בשמירת הגדרות: ' + (data.message || 'שגיאה לא ידועה'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error saving ticket settings:', error);
        showAlert('שגיאה בשמירת הגדרות: ' + error.message, 'danger');
    });
}