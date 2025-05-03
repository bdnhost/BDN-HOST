// dashboard.js - Dashboard functionality and charts

/**
 * Bulk delete handler for records
 * @param {string} tableName - Name of the table to delete from
 * @param {Array} ids - Array of record IDs to delete
 * @param {Function} onSuccess - Callback function on successful deletion
 */
function bulkDelete(tableName, ids, onSuccess) {
  if (!tableName || !ids || !ids.length) {
    showErrorAlert('נא לבחור לפחות רשומה אחת למחיקה');
    return;
  }
  
  // Confirm deletion
  if (!confirm(`האם למחוק ${ids.length} רשומות נבחרות? פעולה זו אינה ניתנת לביטול.`)) {
    return;
  }
  
  // Show loading indicator
  const loadingOverlay = document.createElement('div');
  loadingOverlay.className = 'loading-overlay';
  loadingOverlay.innerHTML = `
    <div class="spinner-border text-primary" role="status">
      <span class="visually-hidden">טוען...</span>
    </div>
    <p>מוחק ${ids.length} רשומות...</p>
  `;
  document.body.appendChild(loadingOverlay);
  
  // Send delete request
  fetch('/api/bulk-delete', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Requested-With': 'XMLHttpRequest'
    },
    body: JSON.stringify({
      table: tableName,
      ids: ids
    })
  })
  .then(response => response.json())
  .then(data => {
    // Remove loading indicator
    document.body.removeChild(loadingOverlay);
    
    if (data.status === 'success') {
      // Show success message
      const alertContainer = document.getElementById('alert-container');
      if (alertContainer) {
        const alertHtml = `
          <div class="alert alert-success alert-dismissible fade show" role="alert">
            ${data.message}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
          </div>
        `;
        alertContainer.innerHTML = alertHtml;
      }
      
      // Call success callback
      if (typeof onSuccess === 'function') {
        onSuccess(data);
      }
    } else {
      showErrorAlert(data.message || 'שגיאה בביצוע המחיקה');
    }
  })
  .catch(error => {
    // Remove loading indicator
    document.body.removeChild(loadingOverlay);
    showErrorAlert('שגיאה בתקשורת עם השרת: ' + error.message);
  });
}

/**
 * Handle bulk selection and delete for a table
 * @param {string} tableId - ID of the table element
 * @param {string} tableName - Name of the table in the database
 * @param {boolean} reload - Whether to reload the page on success
 */
function setupBulkActions(tableId, tableName, reload = true) {
  const table = document.getElementById(tableId);
  if (!table) return;
  
  // Add bulk actions container
  const actionsContainer = document.createElement('div');
  actionsContainer.className = 'bulk-actions mb-3 d-flex align-items-center';
  actionsContainer.innerHTML = `
    <div class="form-check me-2">
      <input class="form-check-input" type="checkbox" id="${tableId}-select-all">
      <label class="form-check-label" for="${tableId}-select-all">בחר הכל</label>
    </div>
    <button class="btn btn-danger btn-sm me-2 bulk-delete-btn" disabled>
      <i class="bi bi-trash"></i> מחק נבחרים
    </button>
    <span class="selection-count">0 נבחרו</span>
  `;
  
  table.parentNode.insertBefore(actionsContainer, table);
  
  // Get elements
  const selectAllCheckbox = document.getElementById(`${tableId}-select-all`);
  const bulkDeleteBtn = actionsContainer.querySelector('.bulk-delete-btn');
  const selectionCount = actionsContainer.querySelector('.selection-count');
  
  // Add checkboxes to rows if they don't exist
  const rows = table.querySelectorAll('tbody tr');
  rows.forEach(row => {
    // Skip if row already has a checkbox
    if (row.querySelector('.bulk-select')) return;
    
    // Get record ID
    const id = row.dataset.id || row.id || '';
    if (!id) return;
    
    // Create checkbox cell
    const checkCell = document.createElement('td');
    checkCell.className = 'text-center';
    checkCell.innerHTML = `
      <div class="form-check">
        <input class="form-check-input bulk-select" type="checkbox" value="${id}">
      </div>
    `;
    
    // Add checkbox to row
    row.insertBefore(checkCell, row.firstChild);
  });
  
  // Add header checkbox column if needed
  const headerRow = table.querySelector('thead tr');
  if (headerRow && !headerRow.querySelector('.bulk-select-header')) {
    const headerCell = document.createElement('th');
    headerCell.className = 'bulk-select-header text-center';
    headerCell.width = '40px';
    headerRow.insertBefore(headerCell, headerRow.firstChild);
  }
  
  // Update selection count and button state
  function updateSelectionUI() {
    const checkedBoxes = table.querySelectorAll('.bulk-select:checked');
    const count = checkedBoxes.length;
    
    selectionCount.textContent = `${count} נבחרו`;
    bulkDeleteBtn.disabled = count === 0;
    
    // Update select all checkbox state
    const allCheckboxes = table.querySelectorAll('.bulk-select');
    selectAllCheckbox.checked = count > 0 && count === allCheckboxes.length;
    selectAllCheckbox.indeterminate = count > 0 && count < allCheckboxes.length;
  }
  
  // Select all checkbox handler
  selectAllCheckbox.addEventListener('change', function() {
    const checkboxes = table.querySelectorAll('.bulk-select');
    checkboxes.forEach(checkbox => {
      checkbox.checked = this.checked;
    });
    updateSelectionUI();
  });
  
  // Individual checkbox handler
  table.addEventListener('change', function(e) {
    if (e.target.classList.contains('bulk-select')) {
      updateSelectionUI();
    }
  });
  
  // Bulk delete button handler
  bulkDeleteBtn.addEventListener('click', function() {
    const checkedBoxes = table.querySelectorAll('.bulk-select:checked');
    const ids = Array.from(checkedBoxes).map(cb => cb.value);
    
    bulkDelete(tableName, ids, function(data) {
      if (reload) {
        // Reload the page after a short delay
        setTimeout(() => window.location.reload(), 1500);
      } else {
        // Remove the deleted rows from the table
        ids.forEach(id => {
          const row = table.querySelector(`tr[data-id="${id}"], tr#${id}`);
          if (row) row.remove();
        });
        updateSelectionUI();
      }
    });
  });
}

document.addEventListener('DOMContentLoaded', function() {
  // Initialize dashboard components
  initDashboard();
  
  // Load analytics data for charts
  loadAnalyticsData();
});

function initDashboard() {
  // Initialize tooltips
  const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
  
  // Set up refresh button
  const refreshBtn = document.getElementById('refresh-data');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', function() {
      loadAnalyticsData();
      // Add spinner class during refresh
      this.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Refreshing...';
      setTimeout(() => {
        this.innerHTML = '<i class="feather-refresh-cw"></i> Refresh';
      }, 1000);
    });
  }
}

function loadAnalyticsData() {
  // Get analytics data for different time periods
  fetch('/api/analytics?days=7')
    .then(response => response.json())
    .then(data => {
      renderMessagesChart(data);
      renderResponseTypesChart(data);
      renderResponseTimeChart(data);
    })
    .catch(error => {
      console.error('Error loading analytics data:', error);
      showErrorAlert('Failed to load analytics data. Please try again later.');
    });
}

function renderMessagesChart(data) {
  const ctx = document.getElementById('messagesChart');
  if (!ctx) return;
  
  // Destroy existing chart if any
  if (window.messagesChart && typeof window.messagesChart.destroy === 'function') {
    window.messagesChart.destroy();
  } else {
    // Reset chart variable if it exists but is not a valid Chart instance
    window.messagesChart = null;
  }
  
  window.messagesChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.dates,
      datasets: [
        {
          label: 'Messages Received',
          data: data.messages_received,
          borderColor: 'rgba(75, 192, 192, 1)',
          backgroundColor: 'rgba(75, 192, 192, 0.2)',
          tension: 0.3,
          fill: true
        },
        {
          label: 'Messages Sent',
          data: data.messages_sent,
          borderColor: 'rgba(54, 162, 235, 1)',
          backgroundColor: 'rgba(54, 162, 235, 0.2)',
          tension: 0.3,
          fill: true
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
        },
        title: {
          display: true,
          text: 'Message Volume'
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            precision: 0
          }
        }
      }
    }
  });
}

function renderResponseTypesChart(data) {
  const ctx = document.getElementById('responseTypesChart');
  if (!ctx) return;
  
  // Destroy existing chart if any
  if (window.responseTypesChart && typeof window.responseTypesChart.destroy === 'function') {
    window.responseTypesChart.destroy();
  } else {
    // Reset chart variable if it exists but is not a valid Chart instance
    window.responseTypesChart = null;
  }
  
  // Calculate totals for the pie chart
  const aiTotal = data.ai_responses ? data.ai_responses.reduce((a, b) => a + b, 0) : 45;
  const templateTotal = data.template_responses ? data.template_responses.reduce((a, b) => a + b, 0) : 35;
  const manualTotal = data.manual_responses ? data.manual_responses.reduce((a, b) => a + b, 0) : 20;
  
  // Get selected data source
  const sourceSelector = document.querySelector('.source-selector.active');
  const source = sourceSelector ? sourceSelector.dataset.source : 'all';
  
  // Prepare chart data based on source
  let chartData;
  
  if (source === 'category') {
    // By business category
    chartData = {
      labels: ['נדל"ן', 'פיתוח אתרים', 'קורסים והדרכות'],
      datasets: [{
        label: 'AI Generated',
        data: [40, 55, 35],
        backgroundColor: 'rgba(255, 159, 64, 0.7)',
        borderColor: 'rgba(255, 159, 64, 1)',
        borderWidth: 1
      }, {
        label: 'Template',
        data: [42, 25, 40],
        backgroundColor: 'rgba(153, 102, 255, 0.7)',
        borderColor: 'rgba(153, 102, 255, 1)',
        borderWidth: 1
      }, {
        label: 'Manual',
        data: [18, 20, 25],
        backgroundColor: 'rgba(255, 99, 132, 0.7)',
        borderColor: 'rgba(255, 99, 132, 1)',
        borderWidth: 1
      }]
    };
    
    window.responseTypesChart = new Chart(ctx, {
      type: 'bar',
      data: chartData,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'bottom',
          },
          title: {
            display: true,
            text: 'סוגי תגובות לפי תחום'
          }
        },
        scales: {
          x: {
            stacked: true,
          },
          y: {
            stacked: true,
            beginAtZero: true,
            max: 100
          }
        }
      }
    });
  } else {
    // All responses
    chartData = {
      labels: ['AI אוטומטי', 'תבניות', 'ידני'],
      datasets: [{
        data: [aiTotal, templateTotal, manualTotal],
        backgroundColor: [
          'rgba(255, 159, 64, 0.7)',
          'rgba(153, 102, 255, 0.7)',
          'rgba(255, 99, 132, 0.7)'
        ],
        borderColor: [
          'rgba(255, 159, 64, 1)',
          'rgba(153, 102, 255, 1)',
          'rgba(255, 99, 132, 1)'
        ],
        borderWidth: 1
      }]
    };
    
    window.responseTypesChart = new Chart(ctx, {
      type: 'doughnut',
      data: chartData,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: false
          },
          title: {
            display: true,
            text: 'סוגי תגובות'
          }
        }
      }
    });
  }
  
  // Set up source selector buttons
  document.querySelectorAll('.source-selector').forEach(button => {
    button.addEventListener('click', function() {
      document.querySelectorAll('.source-selector').forEach(b => b.classList.remove('active'));
      this.classList.add('active');
      renderResponseTypesChart(data);
    });
  });
}

function renderResponseTimeChart(data) {
  const ctx = document.getElementById('responseTimeChart');
  if (!ctx) return;
  
  // Destroy existing chart if any
  if (window.responseTimeChart && typeof window.responseTimeChart.destroy === 'function') {
    window.responseTimeChart.destroy();
  } else {
    // Reset chart variable if it exists but is not a valid Chart instance
    window.responseTimeChart = null;
  }
  
  // Get time selector type
  const timeSelector = document.querySelector('.time-selector.active');
  const timeType = timeSelector ? timeSelector.dataset.type : 'avg';
  
  // Prepare data based on time selector type
  let chartData;
  let chartTitle;
  let yAxisLabel;
  
  // Business categories
  const categories = ['נדל"ן', 'פיתוח אתרים', 'קורסים והדרכות'];
  
  // Default dates (last 7 days)
  const defaultDates = [];
  const today = new Date();
  for (let i = 6; i >= 0; i--) {
    const date = new Date(today);
    date.setDate(today.getDate() - i);
    defaultDates.push(date.toLocaleDateString('he-IL', {day: 'numeric', month: 'numeric'}));
  }
  
  if (timeType === 'fastest') {
    // Fastest response times
    chartData = {
      labels: categories,
      datasets: [{
        label: 'תגובות מהירות (דקות)',
        data: [1.2, 2.5, 0.8],
        backgroundColor: 'rgba(75, 192, 192, 0.7)',
        borderColor: 'rgba(75, 192, 192, 1)',
        borderWidth: 1
      }]
    };
    chartTitle = 'זמן תגובה מהיר ביותר';
    yAxisLabel = 'דקות';
  } else if (timeType === 'slowest') {
    // Slowest response times
    chartData = {
      labels: categories,
      datasets: [{
        label: 'תגובות איטיות (דקות)',
        data: [15.8, 18.2, 10.5],
        backgroundColor: 'rgba(255, 99, 132, 0.7)',
        borderColor: 'rgba(255, 99, 132, 1)',
        borderWidth: 1
      }]
    };
    chartTitle = 'זמן תגובה איטי ביותר';
    yAxisLabel = 'דקות';
  } else {
    // Average response times by category over time
    chartData = {
      labels: defaultDates,
      datasets: [
        {
          label: 'נדל"ן',
          data: [5.3, 4.9, 5.5, 5.0, 5.2, 5.1, 5.2],
          backgroundColor: 'rgba(54, 162, 235, 0.7)',
          borderColor: 'rgba(54, 162, 235, 1)',
          borderWidth: 1
        },
        {
          label: 'פיתוח אתרים',
          data: [9.2, 8.7, 8.5, 8.9, 8.6, 8.7, 8.7],
          backgroundColor: 'rgba(75, 192, 192, 0.7)',
          borderColor: 'rgba(75, 192, 192, 1)',
          borderWidth: 1
        },
        {
          label: 'קורסים',
          data: [4.2, 3.9, 3.6, 4.0, 3.7, 3.5, 3.8],
          backgroundColor: 'rgba(255, 159, 64, 0.7)',
          borderColor: 'rgba(255, 159, 64, 1)',
          borderWidth: 1
        }
      ]
    };
    chartTitle = 'זמן תגובה ממוצע לפי תחום';
    yAxisLabel = 'דקות';
  }
  
  window.responseTimeChart = new Chart(ctx, {
    type: 'line',
    data: chartData,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
        },
        title: {
          display: true,
          text: chartTitle
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: yAxisLabel
          }
        }
      }
    }
  });
  
  // Set up time selector buttons
  document.querySelectorAll('.time-selector').forEach(selector => {
    selector.addEventListener('click', function(e) {
      e.preventDefault();
      document.querySelectorAll('.time-selector').forEach(s => s.classList.remove('active'));
      this.classList.add('active');
      // Update dropdown button text
      const dropdownButton = document.getElementById('timeRangeDropdown');
      if (dropdownButton) {
        dropdownButton.textContent = this.textContent;
      }
      renderResponseTimeChart(data);
    });
  });
}

function showErrorAlert(message) {
  const alertContainer = document.getElementById('alert-container');
  if (alertContainer) {
    const alertHtml = `
      <div class="alert alert-danger alert-dismissible fade show" role="alert">
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
      </div>
    `;
    alertContainer.innerHTML = alertHtml;
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
      const alert = bootstrap.Alert.getOrCreateInstance(document.querySelector('.alert'));
      if (alert) {
        alert.close();
      }
    }, 5000);
  }
}
