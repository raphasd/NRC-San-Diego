/**
 * Timezone Handler for Restaurant Management System
 * Handles local date/time operations to fix timezone issues
 */

class TimezoneHandler {
    constructor() {
        this.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        this.init();
    }

    init() {
        // Set default date inputs to today's local date
        this.setTodayAsDefault();
        
        // Update any "today" displays with correct local date
        this.updateTodayDisplays();
        
        // Set up date form handlers
        this.setupDateFormHandlers();
    }

    /**
     * Get today's date in YYYY-MM-DD format (local timezone)
     */
    getTodayLocal() {
        const today = new Date();
        const year = today.getFullYear();
        const month = String(today.getMonth() + 1).padStart(2, '0');
        const day = String(today.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    }

    /**
     * Get current date in DD/MM/YYYY format (Brazilian style)
     */
    getTodayBR() {
        const today = new Date();
        const day = String(today.getDate()).padStart(2, '0');
        const month = String(today.getMonth() + 1).padStart(2, '0');
        const year = today.getFullYear();
        return `${day}/${month}/${year}`;
    }

    /**
     * Convert date to local timezone for comparison
     */
    dateToLocal(dateString) {
        if (!dateString) return null;
        const date = new Date(dateString);
        return new Date(date.getTime() + date.getTimezoneOffset() * 60000);
    }

    /**
     * Check if a date is today (local timezone)
     */
    isToday(dateString) {
        if (!dateString) return false;
        const date = new Date(dateString);
        const today = new Date();
        
        return date.getDate() === today.getDate() &&
               date.getMonth() === today.getMonth() &&
               date.getFullYear() === today.getFullYear();
    }

    /**
     * Set default values for date inputs to today's local date
     */
    setTodayAsDefault() {
        const dateInputs = document.querySelectorAll('input[type="date"]');
        const todayLocal = this.getTodayLocal();
        
        dateInputs.forEach(input => {
            if (!input.value && input.name === 'date') {
                input.value = todayLocal;
            }
        });
    }

    /**
     * Update displays that show "today" information
     */
    updateTodayDisplays() {
        // Update any elements that show today's date
        const todayElements = document.querySelectorAll('[data-today-display]');
        const todayBR = this.getTodayBR();
        
        todayElements.forEach(element => {
            element.textContent = todayBR;
        });

        // Update sales calculations for today
        this.recalculateTodaySales();
    }

    /**
     * Recalculate today's sales using local timezone
     */
    recalculateTodaySales() {
        const todayLocal = this.getTodayLocal();
        let todayTotal = 0;

        // Look for sales data in dashboard format
        const dashboardSales = document.querySelectorAll('#salesData [data-sale-date]');
        console.log('Dashboard sales found:', dashboardSales.length);
        console.log('Today local:', todayLocal);
        
        dashboardSales.forEach(row => {
            const saleDate = row.getAttribute('data-sale-date');
            const saleAmount = parseFloat(row.getAttribute('data-sale-amount') || 0);
            console.log('Checking sale:', saleDate, 'amount:', saleAmount, 'matches:', saleDate === todayLocal);
            
            if (saleDate === todayLocal) {
                todayTotal += saleAmount;
            }
        });

        // Look for sales data in sales page format
        const salesPageRows = document.querySelectorAll('.sale-entry[data-date]');
        console.log('Sales page rows found:', salesPageRows.length);
        
        salesPageRows.forEach(row => {
            const saleDate = row.getAttribute('data-date');
            const saleAmount = parseFloat(row.getAttribute('data-amount') || 0);
            console.log('Checking sale page row:', saleDate, 'amount:', saleAmount, 'matches:', saleDate === todayLocal);
            
            if (saleDate === todayLocal) {
                todayTotal += saleAmount;
            }
        });

        console.log('Final today total:', todayTotal);

        // Update today's sales display
        const todaySalesElements = document.querySelectorAll('[data-today-sales]');
        console.log('Today sales elements found:', todaySalesElements.length);
        
        todaySalesElements.forEach(element => {
            const formattedAmount = `R$ ${todayTotal.toLocaleString('pt-BR', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            })}`;
            console.log('Setting element text to:', formattedAmount);
            element.textContent = formattedAmount;
        });

        // Also update the display that shows today's date
        const todayDisplayElements = document.querySelectorAll('[data-today-display]');
        const todayBR = this.getTodayBR();
        
        todayDisplayElements.forEach(element => {
            element.textContent = todayBR;
        });
    }

    /**
     * Setup form handlers to ensure proper date handling
     */
    setupDateFormHandlers() {
        // Intercept sale form submissions to validate dates
        const saleForms = document.querySelectorAll('form[data-sale-form]');
        
        saleForms.forEach(form => {
            form.addEventListener('submit', (e) => {
                const dateInput = form.querySelector('input[name="date"]');
                if (dateInput && !dateInput.value) {
                    dateInput.value = this.getTodayLocal();
                }
            });
        });
    }

    /**
     * Filter sales table by local date
     */
    filterSalesByDate(filterType = 'today') {
        const salesRows = document.querySelectorAll('.sale-entry[data-date], [data-sale-date]');
        const today = new Date();
        const todayString = this.getTodayLocal();
        
        salesRows.forEach(row => {
            const saleDateStr = row.getAttribute('data-date') || row.getAttribute('data-sale-date');
            let shouldShow = true;
            
            if (saleDateStr) {
                const saleDate = new Date(saleDateStr + 'T00:00:00');
                
                switch (filterType) {
                    case 'today':
                        shouldShow = saleDateStr === todayString;
                        break;
                    case 'yesterday':
                        const yesterday = new Date(today);
                        yesterday.setDate(yesterday.getDate() - 1);
                        const yesterdayString = yesterday.getFullYear() + '-' + 
                                             String(yesterday.getMonth() + 1).padStart(2, '0') + '-' + 
                                             String(yesterday.getDate()).padStart(2, '0');
                        shouldShow = saleDateStr === yesterdayString;
                        break;
                    case 'this_week':
                        const startOfWeek = new Date(today);
                        startOfWeek.setDate(today.getDate() - today.getDay());
                        const startOfWeekString = startOfWeek.getFullYear() + '-' + 
                                                String(startOfWeek.getMonth() + 1).padStart(2, '0') + '-' + 
                                                String(startOfWeek.getDate()).padStart(2, '0');
                        shouldShow = saleDateStr >= startOfWeekString;
                        break;
                    case 'all':
                        shouldShow = true;
                        break;
                    default:
                        shouldShow = true;
                }
            }
            
            row.style.display = shouldShow ? '' : 'none';
        });
        
        // Update count of visible sales
        this.updateVisibleSalesCount();
    }

    /**
     * Update count of visible sales
     */
    updateVisibleSalesCount() {
        const visibleSales = document.querySelectorAll('.sale-entry[data-date]:not([style*="display: none"]), [data-sale-date]:not([style*="display: none"])');
        const countElements = document.querySelectorAll('[data-sales-count]');
        
        countElements.forEach(element => {
            element.textContent = visibleSales.length;
        });
    }
}

// Initialize timezone handler when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.timezoneHandler = new TimezoneHandler();
    
    // Add quick filter buttons for sales
    const filterContainer = document.getElementById('salesQuickFilters');
    if (filterContainer) {
        const filters = [
            { key: 'today', label: 'Hoje' },
            { key: 'yesterday', label: 'Ontem' },
            { key: 'this_week', label: 'Esta Semana' },
            { key: 'all', label: 'Todas' }
        ];
        
        filters.forEach(filter => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'btn btn-outline-primary btn-sm me-2';
            button.textContent = filter.label;
            button.addEventListener('click', () => {
                // Remove active class from all buttons
                filterContainer.querySelectorAll('button').forEach(btn => {
                    btn.classList.remove('active');
                });
                // Add active class to clicked button
                button.classList.add('active');
                // Filter sales
                window.timezoneHandler.filterSalesByDate(filter.key);
            });
            
            // Set 'Hoje' as default active
            if (filter.key === 'today') {
                button.classList.add('active');
            }
            
            filterContainer.appendChild(button);
        });
    }
});