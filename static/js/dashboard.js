// dashboard.js - Dashboard functionality and charts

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
  if (window.messagesChart) {
    window.messagesChart.destroy();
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
  if (window.responseTypesChart) {
    window.responseTypesChart.destroy();
  }
  
  // Calculate totals for the pie chart
  const aiTotal = data.ai_responses.reduce((a, b) => a + b, 0);
  const templateTotal = data.template_responses.reduce((a, b) => a + b, 0);
  const manualTotal = data.manual_responses.reduce((a, b) => a + b, 0);
  
  window.responseTypesChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['AI Generated', 'Template', 'Manual'],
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
          text: 'Response Types'
        }
      }
    }
  });
}

function renderResponseTimeChart(data) {
  const ctx = document.getElementById('responseTimeChart');
  if (!ctx) return;
  
  // Destroy existing chart if any
  if (window.responseTimeChart) {
    window.responseTimeChart.destroy();
  }
  
  // Convert response times from seconds to minutes for better readability
  const responseTimesInMinutes = data.average_response_times.map(time => time / 60);
  
  window.responseTimeChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.dates,
      datasets: [{
        label: 'Average Response Time (minutes)',
        data: responseTimesInMinutes,
        backgroundColor: 'rgba(75, 192, 192, 0.7)',
        borderColor: 'rgba(75, 192, 192, 1)',
        borderWidth: 1
      }]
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
          text: 'Average Response Time'
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Minutes'
          }
        }
      }
    }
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
