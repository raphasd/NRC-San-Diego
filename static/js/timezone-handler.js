/**
 * Simple timezone handler for São Paulo, Brazil
 */

function initTimezoneHandler() {
    // Get today's date in São Paulo timezone (simplified)
    function getTodayLocal() {
        try {
            const saoPauloTime = new Date().toLocaleString("en-CA", {
                timeZone: "America/Sao_Paulo",
                year: "numeric",
                month: "2-digit",
                day: "2-digit"
            });
            return saoPauloTime;
        } catch (e) {
            // Fallback to server-provided date if timezone API fails
            const today = new Date();
            const year = today.getFullYear();
            const month = String(today.getMonth() + 1).padStart(2, '0');
            const day = String(today.getDate()).padStart(2, '0');
            return `${year}-${month}-${day}`;
        }
    }

    // Set today's date as default for date inputs
    function setTodayAsDefault() {
        try {
            const dateInputs = document.querySelectorAll('input[type="date"]');
            const todayLocal = getTodayLocal();
            
            dateInputs.forEach(input => {
                if (!input.value && input.name === 'date') {
                    input.value = todayLocal;
                }
            });
        } catch (e) {
            // Silently fail if there are issues
        }
    }

    // Initialize
    setTodayAsDefault();
    
    return {
        getTodayLocal: getTodayLocal
    };
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
        window.timezoneHandler = initTimezoneHandler();
    });
} else {
    window.timezoneHandler = initTimezoneHandler();
}