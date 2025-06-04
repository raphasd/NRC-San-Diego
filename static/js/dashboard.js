// Dashboard JavaScript - Chart rendering and functionality

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips if bootstrap is available
    if (typeof bootstrap !== 'undefined') {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    // Wait for Chart.js to load
    if (typeof Chart === 'undefined') {
        console.warn('Chart.js não está carregado');
        return;
    }

    // Create sales chart with embedded data
    const salesChart = document.getElementById('salesChart');
    if (salesChart) {
        try {
            // Use the data passed from the template
            const salesData = {{ sales_amounts|safe }};
            const salesLabels = {{ sales_dates|safe }};
            
            if (salesData && salesData.length > 0) {
                new Chart(salesChart, {
                    type: 'line',
                    data: {
                        labels: salesLabels,
                        datasets: [{
                            label: 'Vendas Diárias',
                            data: salesData,
                            borderColor: 'rgb(40, 167, 69)',
                            backgroundColor: 'rgba(40, 167, 69, 0.1)',
                            tension: 0.1,
                            fill: true,
                            borderWidth: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    callback: function(value) {
                                        return 'R$ ' + value.toFixed(2);
                                    }
                                }
                            }
                        },
                        plugins: {
                            legend: {
                                display: true,
                                position: 'top'
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        return 'Vendas: R$ ' + context.raw.toFixed(2);
                                    }
                                }
                            }
                        }
                    }
                });
            } else {
                salesChart.parentElement.innerHTML = '<div class="alert alert-info text-center">Nenhum dado de vendas disponível</div>';
            }
        } catch (e) {
            console.error('Erro ao criar gráfico de vendas:', e);
            salesChart.parentElement.innerHTML = '<div class="alert alert-warning text-center">Erro ao carregar gráfico de vendas</div>';
        }
    }
    
    // Create expenses chart with embedded data
    const expensesChart = document.getElementById('expensesChart');
    if (expensesChart) {
        try {
            // Use the data passed from the template
            const expensesData = {{ expense_amounts|safe }};
            const expensesLabels = {{ expense_dates|safe }};
            
            if (expensesData && expensesData.length > 0) {
                new Chart(expensesChart, {
                    type: 'line',
                    data: {
                        labels: expensesLabels,
                        datasets: [{
                            label: 'Despesas Diárias',
                            data: expensesData,
                            borderColor: 'rgb(220, 53, 69)',
                            backgroundColor: 'rgba(220, 53, 69, 0.1)',
                            tension: 0.1,
                            fill: true,
                            borderWidth: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    callback: function(value) {
                                        return 'R$ ' + value.toFixed(2);
                                    }
                                }
                            }
                        },
                        plugins: {
                            legend: {
                                display: true,
                                position: 'top'
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        return 'Despesas: R$ ' + context.raw.toFixed(2);
                                    }
                                }
                            }
                        }
                    }
                });
            } else {
                expensesChart.parentElement.innerHTML = '<div class="alert alert-info text-center">Nenhum dado de despesas disponível</div>';
            }
        } catch (e) {
            console.error('Erro ao criar gráfico de despesas:', e);
            expensesChart.parentElement.innerHTML = '<div class="alert alert-warning text-center">Erro ao carregar gráfico de despesas</div>';
        }
    }
    
    // Create inventory status chart
    const inventoryChart = document.getElementById('inventoryStatusChart');
    if (inventoryChart) {
        try {
            const lowStock = parseInt(inventoryChart.dataset.lowStock || '0');
            const normalStock = parseInt(inventoryChart.dataset.normalStock || '0');
            
            if (lowStock > 0 || normalStock > 0) {
                new Chart(inventoryChart, {
                    type: 'doughnut',
                    data: {
                        labels: ['Estoque Baixo', 'Estoque Normal'],
                        datasets: [{
                            data: [lowStock, normalStock],
                            backgroundColor: [
                                'rgba(220, 53, 69, 0.8)',
                                'rgba(40, 167, 69, 0.8)'
                            ],
                            borderColor: [
                                'rgba(220, 53, 69, 1)',
                                'rgba(40, 167, 69, 1)'
                            ],
                            borderWidth: 2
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
                                callbacks: {
                                    label: function(context) {
                                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                        const percentage = Math.round((context.raw / total) * 100);
                                        return context.label + ': ' + context.raw + ' itens (' + percentage + '%)';
                                    }
                                }
                            }
                        }
                    }
                });
            } else {
                inventoryChart.parentElement.innerHTML = '<div class="alert alert-info text-center">Nenhum item no estoque</div>';
            }
        } catch (e) {
            console.error('Erro ao criar gráfico de estoque:', e);
            inventoryChart.parentElement.innerHTML = '<div class="alert alert-warning text-center">Erro ao carregar gráfico de estoque</div>';
        }
    }
    
    // Create waste reasons chart
    const wasteChart = document.getElementById('wasteReasonChart');
    if (wasteChart) {
        try {
            const wasteReasons = JSON.parse(wasteChart.dataset.reasons || '[]');
            const wasteAmounts = JSON.parse(wasteChart.dataset.amounts || '[]');
            
            if (wasteReasons.length > 0 && wasteAmounts.length > 0) {
                new Chart(wasteChart, {
                    type: 'doughnut',
                    data: {
                        labels: wasteReasons,
                        datasets: [{
                            data: wasteAmounts,
                            backgroundColor: [
                                'rgba(255, 193, 7, 0.8)',
                                'rgba(220, 53, 69, 0.8)',
                                'rgba(13, 110, 253, 0.8)',
                                'rgba(40, 167, 69, 0.8)',
                                'rgba(111, 66, 193, 0.8)',
                                'rgba(23, 162, 184, 0.8)'
                            ],
                            borderColor: [
                                'rgba(255, 193, 7, 1)',
                                'rgba(220, 53, 69, 1)',
                                'rgba(13, 110, 253, 1)',
                                'rgba(40, 167, 69, 1)',
                                'rgba(111, 66, 193, 1)',
                                'rgba(23, 162, 184, 1)'
                            ],
                            borderWidth: 2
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
                                callbacks: {
                                    label: function(context) {
                                        return context.label + ': R$ ' + context.raw.toFixed(2);
                                    }
                                }
                            }
                        }
                    }
                });
            } else {
                wasteChart.parentElement.innerHTML = '<div class="alert alert-info text-center">Nenhum dado de desperdício disponível</div>';
            }
        } catch (e) {
            console.error('Erro ao criar gráfico de desperdício:', e);
            wasteChart.parentElement.innerHTML = '<div class="alert alert-warning text-center">Erro ao carregar gráfico de desperdício</div>';
        }
    }
});