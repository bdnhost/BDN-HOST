// messaging.js - SMS messaging functionality

document.addEventListener('DOMContentLoaded', function() {
  // Initialize SMS thread view
  initThreadView();
  
  // Initialize Send SMS form
  initSendSmsForm();
  
  // Initialize template selection
  initTemplateSelection();
});

function initThreadView() {
  // Scroll to the bottom of the message thread
  const messageThread = document.getElementById('message-thread');
  if (messageThread) {
    messageThread.scrollTop = messageThread.scrollHeight;
  }
  
  // Add click listener for message details
  const messageItems = document.querySelectorAll('.message-item');
  messageItems.forEach(item => {
    item.addEventListener('click', function() {
      this.querySelector('.message-details').classList.toggle('d-none');
    });
  });
}

function initSendSmsForm() {
  const smsForm = document.getElementById('send-sms-form');
  if (!smsForm) return;
  
  smsForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const submitBtn = this.querySelector('button[type="submit"]');
    const originalBtnText = submitBtn.innerHTML;
    
    // Show sending status
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Sending...';
    
    // Send the SMS
    fetch('/api/sms/send', {
      method: 'POST',
      body: formData
    })
    .then(response => response.json())
    .then(data => {
      if (data.status === 'success') {
        // Clear the form
        document.getElementById('message').value = '';
        document.getElementById('template-id').value = '';
        
        // Show success message
        showAlert('SMS sent successfully!', 'success');
        
        // Refresh the thread after a short delay
        setTimeout(() => {
          if (data.thread_id) {
            window.location.href = `/thread/${data.thread_id}`;
          } else {
            window.location.reload();
          }
        }, 1000);
      } else {
        // Show error message
        showAlert(`Failed to send SMS: ${data.message}`, 'danger');
      }
    })
    .catch(error => {
      console.error('Error sending SMS:', error);
      showAlert('An error occurred while sending the SMS. Please try again.', 'danger');
    })
    .finally(() => {
      // Reset button state
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnText;
    });
  });
}

function initTemplateSelection() {
  const templateSelect = document.getElementById('template-select');
  if (!templateSelect) return;
  
  templateSelect.addEventListener('change', function() {
    const templateId = this.value;
    if (!templateId) return;
    
    // Find the template content
    const templateContent = this.options[this.selectedIndex].getAttribute('data-content');
    if (templateContent) {
      // Set the message content and template ID
      document.getElementById('message').value = templateContent;
      document.getElementById('template-id').value = templateId;
    }
  });
}

function showAlert(message, type = 'info') {
  const alertContainer = document.getElementById('alert-container');
  if (alertContainer) {
    const alertHtml = `
      <div class="alert alert-${type} alert-dismissible fade show" role="alert">
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
      </div>
    `;
    alertContainer.innerHTML = alertHtml;
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
      const alert = document.querySelector('.alert');
      if (alert) {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
      }
    }, 5000);
  }
}

function countSmsCharacters() {
  const messageField = document.getElementById('message');
  const charCounter = document.getElementById('char-count');
  
  if (messageField && charCounter) {
    const maxLength = 160;
    const currentLength = messageField.value.length;
    const remaining = maxLength - currentLength;
    
    charCounter.textContent = `${currentLength}/${maxLength} (${remaining} remaining)`;
    
    // Warn if approaching limit
    if (remaining < 20) {
      charCounter.classList.add('text-danger');
    } else {
      charCounter.classList.remove('text-danger');
    }
  }
}

// Add character counter to message textarea
document.addEventListener('DOMContentLoaded', function() {
  const messageField = document.getElementById('message');
  if (messageField) {
    messageField.addEventListener('input', countSmsCharacters);
    messageField.addEventListener('keyup', countSmsCharacters);
    
    // Initial count
    countSmsCharacters();
  }
});
