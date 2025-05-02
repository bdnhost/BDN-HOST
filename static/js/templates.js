/* 
 * Advanced Template Management System
 * Supports variable management, previews, and more
 */

// Template variable handling
const variableRegex = /\{\{([^}]+)\}\}/g;

// Initialize the template management system
function initTemplateManager() {
    // Initialize character counter
    initCharCounter();
    
    // Initialize variable detection and management
    initVariableDetection();
    
    // Initialize template filtering and search
    initTemplateFilters();
}

// Character counter for template content
function initCharCounter() {
    const contentField = document.getElementById('content');
    const charCounter = document.getElementById('char-count');
    
    if (contentField && charCounter) {
        function updateCharCount() {
            const maxLength = 160;
            const currentLength = contentField.value.length;
            const remaining = maxLength - currentLength;
            
            charCounter.textContent = `${currentLength}/${maxLength} (${remaining} remaining)`;
            
            if (remaining < 20) {
                charCounter.classList.add('text-danger');
            } else {
                charCounter.classList.remove('text-danger');
            }
        }
        
        contentField.addEventListener('input', updateCharCount);
        contentField.addEventListener('keyup', updateCharCount);
        
        // Initial count
        updateCharCount();
    }
}

// Initialize variable detection and management
function initVariableDetection() {
    const contentField = document.getElementById('content');
    const variablesContainer = document.getElementById('variables-container');
    
    if (!contentField || !variablesContainer) return;
    
    function updateVariables() {
        const content = contentField.value;
        const variables = detectVariables(content);
        
        // Clear existing variables
        variablesContainer.innerHTML = '';
        
        if (variables.length === 0) {
            variablesContainer.innerHTML = '<p class="text-muted">No variables detected. Use {{variable_name}} syntax to add variables.</p>';
            return;
        }
        
        // Create variable form fields
        variables.forEach(variable => {
            const varRow = document.createElement('div');
            varRow.className = 'row mb-2 variable-row';
            varRow.innerHTML = `
                <div class="col-md-5">
                    <input type="text" class="form-control var-name" value="${variable}" readonly>
                </div>
                <div class="col-md-7">
                    <input type="text" class="form-control var-description" 
                           name="var_desc_${variable}" 
                           placeholder="Description (e.g. Customer Name)">
                </div>
            `;
            variablesContainer.appendChild(varRow);
        });
    }
    
    contentField.addEventListener('input', updateVariables);
    contentField.addEventListener('blur', updateVariables);
    
    // Initial check
    updateVariables();
}

// Detect variables in template content
function detectVariables(content) {
    const matches = content.match(variableRegex) || [];
    const variables = matches.map(match => match.slice(2, -2).trim());
    
    // Remove duplicates
    return [...new Set(variables)];
}

// Initialize template filtering and search
function initTemplateFilters() {
    const searchInput = document.getElementById('template-search');
    const categoryFilter = document.getElementById('category-filter');
    
    if (!searchInput && !categoryFilter) return;
    
    function filterTemplates() {
        const searchTerm = searchInput ? searchInput.value.toLowerCase() : '';
        const category = categoryFilter ? categoryFilter.value : '';
        
        const templates = document.querySelectorAll('.template-card');
        
        templates.forEach(template => {
            const templateName = template.querySelector('h5').textContent.toLowerCase();
            const templateContent = template.querySelector('.template-content').textContent.toLowerCase();
            const templateCategory = template.querySelector('.badge.bg-secondary').textContent.toLowerCase();
            
            const matchesSearch = searchTerm === '' || 
                                templateName.includes(searchTerm) || 
                                templateContent.includes(searchTerm);
                                
            const matchesCategory = category === '' || templateCategory === category.toLowerCase();
            
            template.closest('.col-md-4').style.display = (matchesSearch && matchesCategory) ? 'block' : 'none';
        });
    }
    
    if (searchInput) {
        searchInput.addEventListener('input', filterTemplates);
    }
    
    if (categoryFilter) {
        categoryFilter.addEventListener('change', filterTemplates);
    }
}

// Preview template with variables populated
function previewTemplate(content, variables) {
    let previewContent = content;
    
    // If variables provided, populate them
    if (variables) {
        for (const [key, value] of Object.entries(variables)) {
            const placeholder = `{{${key}}}`;
            previewContent = previewContent.replace(new RegExp(placeholder, 'g'), value);
        }
    }
    
    // Still show remaining variables in a formatted way
    previewContent = previewContent.replace(variableRegex, '<span class="variable-placeholder">$1</span>');
    
    document.getElementById('preview-content').innerHTML = previewContent;
    
    const previewModal = new bootstrap.Modal(document.getElementById('previewModal'));
    previewModal.show();
}

// Confirm deletion of a template
function confirmDelete(templateId, templateName) {
    document.getElementById('delete-template-name').textContent = templateName;
    document.getElementById('delete-form').action = `/templates/edit/${templateId}`;
    
    const deleteModal = new bootstrap.Modal(document.getElementById('deleteModal'));
    deleteModal.show();
}

// Get variable definitions from form
function getVariableDefinitions() {
    const variables = {};
    const varRows = document.querySelectorAll('.variable-row');
    
    varRows.forEach(row => {
        const nameInput = row.querySelector('.var-name');
        const descInput = row.querySelector('.var-description');
        
        if (nameInput && descInput) {
            variables[nameInput.value] = descInput.value;
        }
    });
    
    return variables;
}

// Apply template to message form
function applyTemplate(templateId, templateContent) {
    // Get the message input field
    const messageInput = document.getElementById('message');
    if (!messageInput) return;
    
    // Set the content
    messageInput.value = templateContent;
    
    // Trigger input event to update character count if needed
    messageInput.dispatchEvent(new Event('input'));
    
    // Close any open template selection modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('templateModal'));
    if (modal) modal.hide();
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initTemplateManager);
