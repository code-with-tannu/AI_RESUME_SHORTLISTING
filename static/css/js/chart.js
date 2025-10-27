// Example custom chart animation script
function renderBarChart(canvasId, labels, data) {
  var ctx = document.getElementById(canvasId).getContext('2d');

  // Gradient fill
  var gradient = ctx.createLinearGradient(0, 0, 0, 400);
  gradient.addColorStop(0, 'rgba(0, 201, 167, 1)');
  gradient.addColorStop(1, 'rgba(0, 140, 255, 0.8)');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Match Score (%)',
        data: data,
        backgroundColor: gradient,
        borderRadius: 12,   // Rounded bar corners
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      scales: {
        y: { 
          beginAtZero: true, 
          max: 100,
          ticks: { color: "#fff", font: { weight: "bold" } }, // white axis text
          grid: { color: "rgba(255,255,255,0.2)" } 
        },
        x: {
          ticks: { color: "#fff" },
          grid: { display: false }
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#333",
          titleColor: "#00c9a7",
          bodyColor: "#fff",
          cornerRadius: 8,
          padding: 12
        }
      },
      animation: {
        duration: 1200,
        easing: 'easeOutQuart',
        delay: (ctx) => ctx.dataIndex * 150 // staggered bars
      }
    }
  });
}
