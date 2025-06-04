// inventory.js - JavaScript functions for inventory management

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Handle delete confirmation modal
    const deleteModal = document.getElementById('deleteModal');
    if (deleteModal) {
        deleteModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const itemId = button.getAttribute('data-bs-item-id');
            const itemName = button.getAttribute('data-bs-item-name');
            
            const modalTitle = deleteModal.querySelector('.modal-title');
            const modalBody = deleteModal.querySelector('.modal-body p');
            const deleteForm = deleteModal.querySelector('#deleteItemForm');
            
            modalTitle.textContent = 'Delete ' + itemName;
            modalBody.textContent = 'Are you sure you want to delete "' + itemName + '"? This action cannot be undone.';
            deleteForm.action = '/inventory/delete/' + itemId;
        });
    }

    // Handle category delete confirmation modal
    const deleteCategoryModal = document.getElementById('deleteCategoryModal');
    if (deleteCategoryModal) {
        deleteCategoryModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const categoryId = button.getAttribute('data-bs-category-id');
            const categoryName = button.getAttribute('data-bs-category-name');
            const itemsCount = button.getAttribute('data-bs-items-count');
            
            const categoryDetails = deleteCategoryModal.querySelector('#categoryDetails');
            const categoryWarning = deleteCategoryModal.querySelector('#categoryWarning');
            const itemsCountSpan = deleteCategoryModal.querySelector('#itemsCount');
            const deleteForm = deleteCategoryModal.querySelector('#deleteCategoryForm');
            
            categoryDetails.textContent = categoryName;
            itemsCountSpan.textContent = itemsCount;
            
            if (parseInt(itemsCount) > 0) {
                categoryWarning.style.display = 'block';
            } else {
                categoryWarning.style.display = 'none';
            }
            
            deleteForm.action = '/inventory/category/delete/' + categoryId;
        });
    }

    // Filter inventory items by category
    const categoryFilter = document.getElementById('categoryFilter');
    if (categoryFilter) {
        categoryFilter.addEventListener('change', function() {
            const selectedCategory = this.value;
            const inventoryItems = document.querySelectorAll('.inventory-item');
            
            inventoryItems.forEach(item => {
                if (selectedCategory === 'all' || item.getAttribute('data-category') === selectedCategory) {
                    item.style.display = '';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // Search inventory items
    const inventorySearch = document.getElementById('inventorySearch');
    if (inventorySearch) {
        inventorySearch.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const inventoryItems = document.querySelectorAll('.inventory-item');
            
            inventoryItems.forEach(item => {
                const itemName = item.getAttribute('data-name').toLowerCase();
                const itemDescription = item.getAttribute('data-description').toLowerCase();
                
                if (itemName.includes(searchTerm) || itemDescription.includes(searchTerm)) {
                    item.style.display = '';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // Show low stock items only
    const lowStockFilter = document.getElementById('lowStockFilter');
    if (lowStockFilter) {
        lowStockFilter.addEventListener('change', function() {
            const inventoryItems = document.querySelectorAll('.inventory-item');
            
            if (this.checked) {
                inventoryItems.forEach(item => {
                    if (item.getAttribute('data-low-stock') === 'true') {
                        item.style.display = '';
                    } else {
                        item.style.display = 'none';
                    }
                });
            } else {
                inventoryItems.forEach(item => {
                    item.style.display = '';
                });
                
                // Reapply category filter if it's active
                if (categoryFilter && categoryFilter.value !== 'all') {
                    const selectedCategory = categoryFilter.value;
                    inventoryItems.forEach(item => {
                        if (item.getAttribute('data-category') !== selectedCategory) {
                            item.style.display = 'none';
                        }
                    });
                }
                
                // Reapply search if it's active
                if (inventorySearch && inventorySearch.value) {
                    const searchTerm = inventorySearch.value.toLowerCase();
                    inventoryItems.forEach(item => {
                        if (item.style.display !== 'none') {
                            const itemName = item.getAttribute('data-name').toLowerCase();
                            const itemDescription = item.getAttribute('data-description').toLowerCase();
                            
                            if (!itemName.includes(searchTerm) && !itemDescription.includes(searchTerm)) {
                                item.style.display = 'none';
                            }
                        }
                    });
                }
            }
        });
    }

    // Handle inventory quantity adjustment
    const quantityButtons = document.querySelectorAll('.quantity-adjust');
    quantityButtons.forEach(button => {
        button.addEventListener('click', function() {
            const itemId = this.getAttribute('data-item-id');
            const action = this.getAttribute('data-action');
            const inputField = document.querySelector(`.quantity-input[data-item-id="${itemId}"]`);
            
            let currentQuantity = parseFloat(inputField.value);
            
            if (action === 'increase') {
                currentQuantity += 1;
            } else if (action === 'decrease') {
                if (currentQuantity > 0) {
                    currentQuantity -= 1;
                }
            }
            
            inputField.value = currentQuantity.toFixed(2);
            
            // Send AJAX request to update quantity
            fetch('/inventory/update_quantity/' + itemId, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                body: JSON.stringify({
                    quantity: currentQuantity
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Update the UI with the new quantity
                    const quantityDisplay = document.querySelector(`.quantity-display[data-item-id="${itemId}"]`);
                    if (quantityDisplay) {
                        quantityDisplay.textContent = currentQuantity.toFixed(2);
                    }
                    
                    // Show success message
                    showNotification('Quantity updated successfully!', 'success');
                    
                    // Update low stock indicator if needed
                    if (data.below_par) {
                        document.querySelector(`.inventory-item[data-item-id="${itemId}"]`).setAttribute('data-low-stock', 'true');
                        const lowStockIndicator = document.querySelector(`.low-stock-indicator[data-item-id="${itemId}"]`);
                        if (lowStockIndicator) {
                            lowStockIndicator.style.display = '';
                        }
                    } else {
                        document.querySelector(`.inventory-item[data-item-id="${itemId}"]`).setAttribute('data-low-stock', 'false');
                        const lowStockIndicator = document.querySelector(`.low-stock-indicator[data-item-id="${itemId}"]`);
                        if (lowStockIndicator) {
                            lowStockIndicator.style.display = 'none';
                        }
                    }
                } else {
                    showNotification('Error updating quantity: ' + data.error, 'danger');
                }
            })
            .catch(error => {
                showNotification('An error occurred: ' + error, 'danger');
            });
        });
    });

    // Helper function to get CSRF token
    function getCsrfToken() {
        return document.querySelector('meta[name="csrf-token"]').getAttribute('content');
    }

    // Helper function to show notification
    function showNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show`;
        notification.setAttribute('role', 'alert');
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;
        
        const notificationsContainer = document.getElementById('notifications');
        if (notificationsContainer) {
            notificationsContainer.appendChild(notification);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                notification.classList.remove('show');
                setTimeout(() => {
                    notification.remove();
                }, 500);
            }, 5000);
        }
    }
});
