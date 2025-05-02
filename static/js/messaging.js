/**
 * messaging.js - Handles SMS sending and template management
 */

function initThreadView() {
    // Initialize SMS sending form
    initSendSmsForm();
    
    // Initialize template selection
    initTemplateSelection();
    
    // Initialize character counter
    countSmsCharacters();
    
    // Auto scroll to bottom of messages
    const threadContainer = document.querySelector('.message-thread');
    if (threadContainer) {
        threadContainer.scrollTop = threadContainer.scrollHeight;
    }
}

function initSendSmsForm() {
    const form = document.getElementById('send-sms-form');
    
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const submitBtn = this.querySelector('button[type="submit"]');
            const originalBtnText = submitBtn.innerHTML;
            
            // Disable button during send
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Sending...';
            
            fetch('/api/sms/send', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'success') {
                    // Show success message
                    showAlert('Message sent successfully', 'success');
                    
                    // Clear form
                    form.reset();
                    document.getElementById('message').value = '';
                    countSmsCharacters();
                    
                    // Reset template select
                    const templateSelect = document.getElementById('template');
                    if (templateSelect) templateSelect.selectedIndex = 0;
                    
                    // Hide template variables if visible
                    const varsContainer = document.getElementById('template-variables-container');
                    if (varsContainer) varsContainer.style.display = 'none';
                    
                    // Reload the page to show the new message or redirect if new thread
                    setTimeout(() => {
                        if (data.thread_id) {
                            window.location.href = `/thread/${data.thread_id}`;
                        } else {
                            window.location.reload();
                        }
                    }, 1000);
                    
                } else {
                    showAlert(`Error: ${data.message || 'Failed to send message'}`, 'danger');
                }
            })
            .catch(error => {
                console.error('Error sending SMS:', error);
                showAlert('Error sending message. Please try again.', 'danger');
            })
            .finally(() => {
                // Reset button
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalBtnText;
            });
        });
    }
}

function initTemplateSelection() {
    const templateSelect = document.getElementById('template-select');
    const messageInput = document.getElementById('message');
    const templateIdField = document.getElementById('template-id');
    
    if (templateSelect && messageInput) {
        templateSelect.addEventListener('change', function() {
            if (this.value) {
                // Get template content and variables
                const selectedOption = this.options[this.selectedIndex];
                const templateContent = selectedOption.getAttribute('data-content');
                const templateVariables = selectedOption.getAttribute('data-variables');
                
                // Update hidden template ID field
                if (templateIdField) {
                    templateIdField.value = this.value;
                }
                
                // If template has variables, show the variable form
                if (templateVariables) {
                    try {
                        showTemplateVariablesForm(templateContent, JSON.parse(templateVariables));
                    } catch (e) {
                        console.error('Error parsing template variables:', e);
                        messageInput.value = templateContent;
                    }
                } else {
                    // No variables, just set the content
                    messageInput.value = templateContent;
                }
                
                countSmsCharacters(); // Update character count
            } else {
                // Clear template ID if no template selected
                if (templateIdField) {
                    templateIdField.value = '';
                }
                
                // Clear message field
                messageInput.value = '';
                countSmsCharacters();
                
                // Hide variables container if visible
                const varsContainer = document.getElementById('template-variables-container');
                if (varsContainer) {
                    varsContainer.style.display = 'none';
                }
            }
        });
    }
}

// Display a form for filling in template variables
function showTemplateVariablesForm(templateContent, variables) {
    // Create or get the variables container
    let varsContainer = document.getElementById('template-variables-container');
    
    if (!varsContainer) {
        varsContainer = document.createElement('div');
        varsContainer.id = 'template-variables-container';
        varsContainer.className = 'mb-3 p-3 border rounded bg-light';
        
        // Insert after the template select
        const templateSelect = document.getElementById('template-select');
        templateSelect.parentNode.insertBefore(varsContainer, templateSelect.nextSibling);
    }
    
    // Clear previous content
    varsContainer.innerHTML = '<h6>Template Variables</h6>';
    
    // Create form for variables
    const varCount = Object.keys(variables).length;
    
    if (varCount === 0) {
        varsContainer.style.display = 'none';
        return;
    }
    
    varsContainer.style.display = 'block';
    
    // Create inputs for each variable
    for (const [varName, varDesc] of Object.entries(variables)) {
        const formGroup = document.createElement('div');
        formGroup.className = 'mb-2';
        
        const label = document.createElement('label');
        label.className = 'form-label';
        label.textContent = varDesc || varName;
        
        const input = document.createElement('input');
        input.type = 'text';
        input.className = 'form-control form-control-sm';
        input.name = `var_${varName}`;
        input.placeholder = `Value for ${varName}`;
        input.dataset.varName = varName;
        
        // Input change updates the message preview
        input.addEventListener('input', () => updateTemplatePreview(templateContent));
        
        formGroup.appendChild(label);
        formGroup.appendChild(input);
        varsContainer.appendChild(formGroup);
    }
    
    // Add Apply button
    const btnRow = document.createElement('div');
    btnRow.className = 'text-end mt-2';
    
    const applyBtn = document.createElement('button');
    applyBtn.type = 'button';
    applyBtn.className = 'btn btn-sm btn-primary';
    applyBtn.textContent = 'Apply Variables';
    applyBtn.addEventListener('click', () => {
        const messageInput = document.getElementById('message');
        if (messageInput) {
            messageInput.value = getRenderedTemplate(templateContent);
            countSmsCharacters();
        }
    });
    
    btnRow.appendChild(applyBtn);
    varsContainer.appendChild(btnRow);
    
    // Set initial preview
    updateTemplatePreview(templateContent);
}

// Update the template preview with current variable values
function updateTemplatePreview(templateContent) {
    const messageInput = document.getElementById('message');
    if (messageInput) {
        messageInput.value = getRenderedTemplate(templateContent);
    }
}

// Get the template with variables replaced
function getRenderedTemplate(templateContent) {
    let result = templateContent;
    
    // Get all variable inputs
    const inputs = document.querySelectorAll('#template-variables-container input[data-var-name]');
    
    // Replace each variable in the template
    inputs.forEach(input => {
        const varName = input.dataset.varName;
        const varValue = input.value.trim();
        
        if (varValue) {
            const placeholder = `{{${varName}}}`;
            result = result.replace(new RegExp(placeholder, 'g'), varValue);
        }
    });
    
    return result;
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
    
    // Auto dismiss after 5 seconds
    setTimeout(() => {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
    }, 5000);
}

function countSmsCharacters() {
    const messageInput = document.getElementById('message');
    const charCounter = document.getElementById('char-count');
    
    if (messageInput && charCounter) {
        const text = messageInput.value;
        const maxSingle = 160;
        const maxMulti = 153;
        const length = text.length;
        
        let msgCount = 1;
        let charsRemaining = maxSingle - length;
        
        if (length > maxSingle) {
            msgCount = Math.ceil(length / maxMulti);
            charsRemaining = (maxMulti * msgCount) - length;
        }
        
        charCounter.textContent = `${length} characters`;
        
        if (msgCount > 1) {
            charCounter.textContent += ` (${msgCount} messages, ${charsRemaining} chars left in current part)`;
        } else {
            charCounter.textContent += ` (${charsRemaining} remaining)`;
        }
        
        if (charsRemaining < 10) {
            charCounter.classList.add('text-danger');
        } else {
            charCounter.classList.remove('text-danger');
        }
    }
}

// Initialize when the DOM is loaded
document.addEventListener('DOMContentLoaded', initThreadView);
