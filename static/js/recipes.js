// recipes.js - JavaScript functions for recipe management

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Handle delete confirmation modal for recipes
    const deleteRecipeModal = document.getElementById('deleteRecipeModal');
    if (deleteRecipeModal) {
        deleteRecipeModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const recipeId = button.getAttribute('data-bs-recipe-id');
            const recipeName = button.getAttribute('data-bs-recipe-name');
            
            const modalTitle = deleteRecipeModal.querySelector('.modal-title');
            const modalBody = deleteRecipeModal.querySelector('.modal-body p');
            const deleteForm = deleteRecipeModal.querySelector('#deleteRecipeForm');
            
            modalTitle.textContent = 'Delete Recipe: ' + recipeName;
            modalBody.textContent = 'Are you sure you want to delete the "' + recipeName + '" recipe? This action cannot be undone.';
            deleteForm.action = '/recipes/delete/' + recipeId;
        });
    }

    // Handle delete confirmation modal for recipe items
    const deleteRecipeItemModal = document.getElementById('deleteRecipeItemModal');
    if (deleteRecipeItemModal) {
        deleteRecipeItemModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const itemId = button.getAttribute('data-bs-item-id');
            const itemName = button.getAttribute('data-bs-item-name');
            
            const modalTitle = deleteRecipeItemModal.querySelector('.modal-title');
            const modalBody = deleteRecipeItemModal.querySelector('.modal-body p');
            const deleteForm = deleteRecipeItemModal.querySelector('#deleteRecipeItemForm');
            
            modalTitle.textContent = 'Remove Ingredient';
            modalBody.textContent = 'Are you sure you want to remove "' + itemName + '" from this recipe?';
            deleteForm.action = '/recipes/delete_item/' + itemId;
        });
    }

    // Update recipe item cost when quantity changes
    const recipeItemQuantityInputs = document.querySelectorAll('.recipe-item-quantity');
    recipeItemQuantityInputs.forEach(input => {
        input.addEventListener('input', function() {
            const itemId = this.getAttribute('data-item-id');
            const costPerUnit = parseFloat(this.getAttribute('data-cost-per-unit'));
            const quantity = parseFloat(this.value) || 0;
            
            const costDisplay = document.querySelector(`.recipe-item-cost[data-item-id="${itemId}"]`);
            if (costDisplay) {
                const totalCost = costPerUnit * quantity;
                costDisplay.textContent = '$' + totalCost.toFixed(2);
            }
            
            // Update total recipe cost
            updateTotalRecipeCost();
        });
    });

    // Calculate recipe cost when inventory item is selected
    const inventoryItemSelect = document.getElementById('inventory_item_id');
    const quantityInput = document.getElementById('quantity');
    const costPreview = document.getElementById('costPreview');
    
    if (inventoryItemSelect && quantityInput && costPreview) {
        function updateCostPreview() {
            const selectedOption = inventoryItemSelect.options[inventoryItemSelect.selectedIndex];
            if (selectedOption) {
                const costPerUnit = parseFloat(selectedOption.getAttribute('data-cost')) || 0;
                const quantity = parseFloat(quantityInput.value) || 0;
                const totalCost = costPerUnit * quantity;
                costPreview.textContent = 'Estimated Cost: $' + totalCost.toFixed(2);
            }
        }
        
        inventoryItemSelect.addEventListener('change', updateCostPreview);
        quantityInput.addEventListener('input', updateCostPreview);
        
        // Initial calculation
        updateCostPreview();
    }

    // Function to update total recipe cost
    function updateTotalRecipeCost() {
        const recipeItems = document.querySelectorAll('.recipe-item');
        let totalCost = 0;
        
        recipeItems.forEach(item => {
            const costText = item.querySelector('.recipe-item-cost').textContent;
            const cost = parseFloat(costText.replace('$', '')) || 0;
            totalCost += cost;
        });
        
        const totalCostDisplay = document.getElementById('totalRecipeCost');
        if (totalCostDisplay) {
            totalCostDisplay.textContent = '$' + totalCost.toFixed(2);
        }
    }

    // Initialize total recipe cost
    updateTotalRecipeCost();

    // Search recipes
    const recipeSearch = document.getElementById('recipeSearch');
    if (recipeSearch) {
        recipeSearch.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const recipeCards = document.querySelectorAll('.recipe-card');
            
            recipeCards.forEach(card => {
                const recipeName = card.getAttribute('data-name').toLowerCase();
                const recipeDescription = card.getAttribute('data-description').toLowerCase();
                
                if (recipeName.includes(searchTerm) || recipeDescription.includes(searchTerm)) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }

    // Sort recipes by name or cost
    const recipeSortSelect = document.getElementById('recipeSort');
    if (recipeSortSelect) {
        recipeSortSelect.addEventListener('change', function() {
            const sortBy = this.value;
            const recipeContainer = document.querySelector('.recipe-container');
            const recipeCards = Array.from(document.querySelectorAll('.recipe-card'));
            
            if (sortBy === 'name-asc') {
                recipeCards.sort((a, b) => {
                    const nameA = a.getAttribute('data-name').toLowerCase();
                    const nameB = b.getAttribute('data-name').toLowerCase();
                    return nameA.localeCompare(nameB);
                });
            } else if (sortBy === 'name-desc') {
                recipeCards.sort((a, b) => {
                    const nameA = a.getAttribute('data-name').toLowerCase();
                    const nameB = b.getAttribute('data-name').toLowerCase();
                    return nameB.localeCompare(nameA);
                });
            } else if (sortBy === 'cost-asc') {
                recipeCards.sort((a, b) => {
                    const costA = parseFloat(a.getAttribute('data-cost'));
                    const costB = parseFloat(b.getAttribute('data-cost'));
                    return costA - costB;
                });
            } else if (sortBy === 'cost-desc') {
                recipeCards.sort((a, b) => {
                    const costA = parseFloat(a.getAttribute('data-cost'));
                    const costB = parseFloat(b.getAttribute('data-cost'));
                    return costB - costA;
                });
            }
            
            // Remove all cards and add them back in sorted order
            recipeCards.forEach(card => card.remove());
            recipeCards.forEach(card => recipeContainer.appendChild(card));
        });
    }

    // Recipe print button
    const printRecipeButton = document.getElementById('printRecipe');
    if (printRecipeButton) {
        printRecipeButton.addEventListener('click', function() {
            window.print();
        });
    }
});
