// dashboard.js - Dashboard charts and functionality

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Sales Chart - 7 Day Trend
    const salesChartCanvas = document.getElementById('salesChart');
    if (salesChartCanvas) {
        const salesDates = JSON.parse(salesChartCanvas.getAttribute('data-dates'));
        const salesAmounts = JSON.parse(salesChartCanvas.getAttribute('data-amounts'));
        createSalesChart('salesChart', salesDates, salesAmounts);
    }

    // Expense Chart - 7 Day Trend
    const expenseChartCanvas = document.getElementById('expenseChart');
    if (expenseChartCanvas) {
        const expenseDates = JSON.parse(expenseChartCanvas.getAttribute('data-dates'));
        const expenseAmounts = JSON.parse(expenseChartCanvas.getAttribute('data-amounts'));
        createExpenseChart('expenseChart', expenseDates, expenseAmounts);
    }

    // Inventory Status Chart
    const inventoryStatusCanvas = document.getElementById('inventoryStatusChart');
    if (inventoryStatusCanvas) {
        const lowStockCount = parseInt(inventoryStatusCanvas.getAttribute('data-low-stock'));
        const normalStockCount = parseInt(inventoryStatusCanvas.getAttribute('data-normal-stock'));
        
        createPieChart('inventoryStatusChart', 
            ['Low Stock', 'Normal Stock'], 
            [lowStockCount, normalStockCount]);
    }

    // Waste by Reason Chart
    const wasteReasonCanvas = document.getElementById('wasteReasonChart');
    if (wasteReasonCanvas) {
        const wasteReasons = JSON.parse(wasteReasonCanvas.getAttribute('data-reasons'));
        const wasteAmounts = JSON.parse(wasteReasonCanvas.getAttribute('data-amounts'));
        
        createPieChart('wasteReasonChart', wasteReasons, wasteAmounts);
    }

    // Sales vs Expenses Chart
    const salesVsExpensesCanvas = document.getElementById('salesVsExpensesChart');
    if (salesVsExpensesCanvas) {
        const compareLabels = JSON.parse(salesVsExpensesCanvas.getAttribute('data-labels'));
        const compareSales = JSON.parse(salesVsExpensesCanvas.getAttribute('data-sales'));
        const compareExpenses = JSON.parse(salesVsExpensesCanvas.getAttribute('data-expenses'));
        
        createSalesVsExpensesChart('salesVsExpensesChart', compareLabels, compareSales, compareExpenses);
    }

    // Handle date range selection for dashboard
    const dateRangeSelect = document.getElementById('dateRangeSelect');
    if (dateRangeSelect) {
        dateRangeSelect.addEventListener('change', function() {
            // Get selected range
            const range = this.value;
            
            // Set the form hidden fields for date range
            const startDateInput = document.getElementById('startDate');
            const endDateInput = document.getElementById('endDate');
            
            const today = new Date();
            let startDate = new Date();
            
            switch (range) {
                case 'last7days':
                    startDate.setDate(today.getDate() - 7);
                    break;
                case 'last30days':
                    startDate.setDate(today.getDate() - 30);
                    break;
                case 'thisMonth':
                    startDate = new Date(today.getFullYear(), today.getMonth(), 1);
                    break;
                case 'lastMonth':
                    startDate = new Date(today.getFullYear(), today.getMonth() - 1, 1);
                    const endOfLastMonth = new Date(today.getFullYear(), today.getMonth(), 0);
                    endDateInput.value = formatDate(endOfLastMonth);
                    break;
                case 'thisYear':
                    startDate = new Date(today.getFullYear(), 0, 1);
                    break;
            }
            
            // Format dates YYYY-MM-DD
            startDateInput.value = formatDate(startDate);
            
            // Only set end date to today if not lastMonth
            if (range !== 'lastMonth') {
                endDateInput.value = formatDate(today);
            }
            
            // Submit the form
            document.getElementById('dateRangeForm').submit();
        });
    }

    // Format date as YYYY-MM-DD
    function formatDate(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    }

    // Refresh dashboard data automatically every 5 minutes
    setInterval(function() {
        if (document.hidden) return; // Don't refresh if tab is not visible
        
        fetch('/dashboard/refresh', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            // Update low stock count
            document.getElementById('lowStockCount').textContent = data.low_stock_count;
            
            // Update total inventory value
            document.getElementById('totalInventoryValue').textContent = '$' + data.total_inventory_value.toFixed(2);
            
            // Update recent waste
            const recentWasteContainer = document.getElementById('recentWaste');
            if (recentWasteContainer && data.recent_waste) {
                recentWasteContainer.innerHTML = '';
                data.recent_waste.forEach(waste => {
                    const wasteItem = document.createElement('li');
                    wasteItem.className = 'list-group-item d-flex justify-content-between align-items-center';
                    wasteItem.innerHTML = `
                        <div>
                            <strong>${waste.item_name}</strong>
                            <span class="text-muted"> - ${waste.quantity} ${waste.unit}</span>
                            <br>
                            <small class="text-muted">${waste.reason}</small>
                        </div>
                        <span class="badge bg-danger rounded-pill">$${waste.cost.toFixed(2)}</span>
                    `;
                    recentWasteContainer.appendChild(wasteItem);
                });
            }
            
            // Update sales chart
            if (data.sales_data && salesChartCanvas) {
                // Destroy current chart
                Chart.getChart('salesChart').destroy();
                
                // Create new chart with updated data
                createSalesChart('salesChart', data.sales_data.dates, data.sales_data.amounts);
            }
            
            // Update expense chart
            if (data.expense_data && expenseChartCanvas) {
                // Destroy current chart
                Chart.getChart('expenseChart').destroy();
                
                // Create new chart with updated data
                createExpenseChart('expenseChart', data.expense_data.dates, data.expense_data.amounts);
            }
        })
        .catch(error => {
            console.error('Error refreshing dashboard:', error);
        });
    }, 300000); // 5 minutes
});
