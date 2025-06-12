/**
 * Timezone Handler for Restaurant Management System
 * Handles local date/time operations to fix timezone issues
 */

function initTimezoneHandler() {
    // Get today's date in São Paulo timezone
    function getTodayLocal() {
        // Get current time in São Paulo timezone
        const saoPauloTime = new Date().toLocaleString("en-CA", {
            timeZone: "America/Sao_Paulo",
            year: "numeric",
            month: "2-digit",
            day: "2-digit"
        });
        return saoPauloTime;
    }

    // Calculate today's sales
    function calculateTodaySales() {
        const todayLocal = getTodayLocal();
        let todayTotal = 0;

        // Look for sales data in dashboard format
        const dashboardSales = document.querySelectorAll('#salesData [data-sale-date]');
        
        dashboardSales.forEach(row => {
            const saleDate = row.getAttribute('data-sale-date');
            const saleAmount = parseFloat(row.getAttribute('data-sale-amount') || 0);
            
            if (saleDate === todayLocal) {
                todayTotal += saleAmount;
            }
        });

        // Look for sales data in sales page format
        const salesPageRows = document.querySelectorAll('.sale-entry[data-date]');
        
        salesPageRows.forEach(row => {
            const saleDate = row.getAttribute('data-date');
            const saleAmount = parseFloat(row.getAttribute('data-amount') || 0);
            
            if (saleDate === todayLocal) {
                todayTotal += saleAmount;
            }
        });

        return todayTotal;
    }

    // Update today's sales display
    function updateTodaySalesDisplay() {
        const todayTotal = calculateTodaySales();
        const todaySalesElements = document.querySelectorAll('[data-today-sales]');
        
        todaySalesElements.forEach(element => {
            const formattedAmount = `R$ ${todayTotal.toLocaleString('pt-BR', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            })}`;
            element.textContent = formattedAmount;
        });
    }

    // Set today's date as default for date inputs
    function setTodayAsDefault() {
        const dateInputs = document.querySelectorAll('input[type="date"]');
        const todayLocal = getTodayLocal();
        
        dateInputs.forEach(input => {
            if (!input.value && input.name === 'date') {
                input.value = todayLocal;
            }
        });
    }
    
    // Add console logging for debugging
    console.log('São Paulo timezone handler initialized');
    console.log('Current São Paulo date:', getTodayLocal());

    // Initialize everything
    setTodayAsDefault();
    updateTodaySalesDisplay();
    
    // Return public methods
    return {
        updateTodaySalesDisplay: updateTodaySalesDisplay,
        getTodayLocal: getTodayLocal
    };
}

// Initialize timezone handler when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.timezoneHandler = initTimezoneHandler();
});