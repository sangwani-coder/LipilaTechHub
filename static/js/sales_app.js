// Revenue Trend Chart
document.addEventListener('DOMContentLoaded', () => {
    const revenueCtx = document.getElementById('revenueChart')?.getContext('2d');
    if (revenueCtx) {
        new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: JSON.parse('{{ revenue_labels|safe }}'),
                datasets: [{
                    label: 'Revenue',
                    data: JSON.parse('{{ revenue_data|safe }}'),
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 2,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Top Products Chart
    const productsCtx = document.getElementById('productsChart')?.getContext('2d');
    if (productsCtx) {
        new Chart(productsCtx, {
            type: 'bar',
            data: {
                labels: JSON.parse('{{ top_products_labels|safe }}'),
                datasets: [{
                    label: 'Sales Volume',
                    data: JSON.parse('{{ top_products_data|safe }}'),
                    backgroundColor: 'rgba(75, 192, 192, 0.6)',
                    borderColor: 'rgba(75, 192, 192, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
});