// charts.js - Chart initialization and rendering functions

// Function to initialize charts on the dashboard page
function initCharts() {
  // Check if Chart.js is loaded
  if (typeof Chart === 'undefined') {
    console.error('Chart.js is not loaded');
    return;
  }
  
  // Set default Chart.js options for consistent styling
  Chart.defaults.color = '#c9d1d9';  // Light gray text for dark theme
  Chart.defaults.borderColor = '#30363d';  // Darker border for dark theme
  Chart.defaults.font.family = "'Segoe UI', system-ui, sans-serif";
  
  // Apply bootstrap theme colors for charts
  const themeColors = {
    primary: getComputedStyle(document.documentElement).getPropertyValue('--bs-primary').trim() || '#0d6efd',
    secondary: getComputedStyle(document.documentElement).getPropertyValue('--bs-secondary').trim() || '#6c757d',
    success: getComputedStyle(document.documentElement).getPropertyValue('--bs-success').trim() || '#198754',
    danger: getComputedStyle(document.documentElement).getPropertyValue('--bs-danger').trim() || '#dc3545',
    warning: getComputedStyle(document.documentElement).getPropertyValue('--bs-warning').trim() || '#ffc107',
    info: getComputedStyle(document.documentElement).getPropertyValue('--bs-info').trim() || '#0dcaf0',
    light: getComputedStyle(document.documentElement).getPropertyValue('--bs-light').trim() || '#f8f9fa',
    dark: getComputedStyle(document.documentElement).getPropertyValue('--bs-dark').trim() || '#212529'
  };
}

// Create a message volume chart
function createMessageVolumeChart(containerId, data) {
  const ctx = document.getElementById(containerId);
  if (!ctx) return null;
  
  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        {
          label: 'Inbound',
          data: data.inbound,
          borderColor: getComputedStyle(document.documentElement).getPropertyValue('--bs-success').trim() || '#198754',
          backgroundColor: hexToRgba(
            getComputedStyle(document.documentElement).getPropertyValue('--bs-success').trim() || '#198754', 
            0.1
          ),
          tension: 0.4,
          fill: true
        },
        {
          label: 'Outbound',
          data: data.outbound,
          borderColor: getComputedStyle(document.documentElement).getPropertyValue('--bs-info').trim() || '#0dcaf0',
          backgroundColor: hexToRgba(
            getComputedStyle(document.documentElement).getPropertyValue('--bs-info').trim() || '#0dcaf0', 
            0.1
          ),
          tension: 0.4,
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
        tooltip: {
          mode: 'index',
          intersect: false,
          backgroundColor: '#343a40',
          titleColor: '#f8f9fa',
          bodyColor: '#f8f9fa',
          borderColor: '#495057',
          borderWidth: 1
        }
      },
      scales: {
        x: {
          grid: {
            color: 'rgba(255, 255, 255, 0.05)'
          }
        },
        y: {
          beginAtZero: true,
          grid: {
            color: 'rgba(255, 255, 255, 0.05)'
          },
          ticks: {
            precision: 0
          }
        }
      }
    }
  });
}

// Create a response types doughnut chart
function createResponseTypesChart(containerId, data) {
  const ctx = document.getElementById(containerId);
  if (!ctx) return null;
  
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['AI Generated', 'Template', 'Manual'],
      datasets: [{
        data: [data.ai, data.template, data.manual],
        backgroundColor: [
          hexToRgba(getComputedStyle(document.documentElement).getPropertyValue('--bs-warning').trim() || '#ffc107', 0.7),
          hexToRgba(getComputedStyle(document.documentElement).getPropertyValue('--bs-info').trim() || '#0dcaf0', 0.7),
          hexToRgba(getComputedStyle(document.documentElement).getPropertyValue('--bs-danger').trim() || '#dc3545', 0.7)
        ],
        borderWidth: 1,
        borderColor: '#343a40'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom'
        },
        tooltip: {
          backgroundColor: '#343a40',
          titleColor: '#f8f9fa',
          bodyColor: '#f8f9fa',
          borderColor: '#495057',
          borderWidth: 1
        }
      },
      cutout: '70%'
    }
  });
}

// Utility function to convert hex color to rgba
function hexToRgba(hex, alpha = 1) {
  if (!hex) return `rgba(0, 0, 0, ${alpha})`;
  
  // Remove # if present
  hex = hex.replace('#', '');
  
  // Convert 3-digit hex to 6-digit
  if (hex.length === 3) {
    hex = hex.split('').map(char => char + char).join('');
  }
  
  // Parse the hex values
  const r = parseInt(hex.substring(0, 2), 16);
  const g = parseInt(hex.substring(2, 4), 16);
  const b = parseInt(hex.substring(4, 6), 16);
  
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Initialize charts when document is loaded
document.addEventListener('DOMContentLoaded', initCharts);
