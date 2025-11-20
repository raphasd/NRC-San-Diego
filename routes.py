from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app import db, app
from models import (
    User, InventoryCategory, InventoryItem, Recipe, 
    RecipeItem, WasteLog, Sale, Expense, Client, Product, SaleItem, DeliveryRegion, ProductCategory
)
from forms import (
    InventoryCategoryForm, InventoryItemForm, RecipeForm, 
    RecipeItemForm, WasteLogForm, SaleForm, ExpenseForm, DateRangeForm, ClientForm, ProductForm, ProductCategoryForm
)
from utils import get_low_stock_items, calculate_total_inventory_value, calculate_waste_stats
from decorators import admin_required

# Create blueprints
main_bp = Blueprint('main', __name__)
inventory_bp = Blueprint('inventory', __name__)
recipes_bp = Blueprint('recipes', __name__)
waste_bp = Blueprint('waste', __name__)
finances_bp = Blueprint('finances', __name__)
reports_bp = Blueprint('reports', __name__)
clients_bp = Blueprint('clients', __name__)

# Main routes
@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    # Redirect to auth.login instead of rendering login template directly
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Role-based dashboard content
    if current_user.is_admin:
        # Admin users see full dashboard with all statistics
        total_items = InventoryItem.query.count()
        total_value = calculate_total_inventory_value()
        low_stock_items = get_low_stock_items()
        recent_waste = WasteLog.query.order_by(WasteLog.created_at.desc()).limit(5).all()
        waste_stats = calculate_waste_stats()
        
        # Get expense data for the last 7 days
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        expense_data = db.session.query(
            func.date(Expense.date).label('date'),
            func.sum(Expense.amount).label('total')
        ).filter(Expense.date >= week_ago).group_by(func.date(Expense.date)).all()
        
        expense_dates = [data.date.strftime('%d/%m/%Y') for data in expense_data]
        expense_amounts = [float(data.total) for data in expense_data]
    else:
        # Non-admin users see limited dashboard with only basic info
        total_items = None
        total_value = None
        low_stock_items = []
        recent_waste = []
        waste_stats = {}
        expense_dates = []
        expense_amounts = []
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
    
    # Sales data visible to all users - get individual sales for proper timezone handling
    recent_sales = Sale.query.filter(Sale.date >= week_ago).order_by(Sale.date.desc()).all()
    
    # Calculate today's sales total
    today_sales_total = Sale.query.filter(Sale.date == today).with_entities(func.sum(Sale.amount)).scalar() or 0
    
    # Aggregate sales by date for charts
    sales_data = db.session.query(
        func.date(Sale.date).label('date'),
        func.sum(Sale.amount).label('total')
    ).filter(Sale.date >= week_ago).group_by(func.date(Sale.date)).all()
    
    sales_dates = [data.date.strftime('%d/%m/%Y') for data in sales_data]
    sales_amounts = [float(data.total) for data in sales_data]
    
    return render_template(
        'dashboard.html',
        title='Dashboard',
        total_items=total_items,
        total_value=total_value,
        low_stock_items=low_stock_items,
        recent_waste=recent_waste,
        recent_sales=recent_sales,
        today_sales_total=today_sales_total,
        sales_dates=sales_dates,
        sales_amounts=sales_amounts,
        expense_dates=expense_dates,
        expense_amounts=expense_amounts,
        waste_stats=waste_stats,
        today=today,
        timedelta=timedelta,
        start_date=week_ago,
        end_date=today,
        is_admin=current_user.is_admin
    )

# Inventory routes
@inventory_bp.route('/')
@login_required
@admin_required
def index():
    categories = InventoryCategory.query.all()
    items = InventoryItem.query.order_by(InventoryItem.name).all()
    low_stock_items = get_low_stock_items()
    return render_template(
        'inventory/index.html',
        title='Inventory',
        categories=categories,
        items=items,
        low_stock_items=low_stock_items
    )

@inventory_bp.route('/category/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_category():
    form = InventoryCategoryForm()
    
    if form.validate_on_submit():
        category = InventoryCategory(
            name=form.name.data,
            description=form.description.data
        )
        db.session.add(category)
        db.session.commit()
        flash('Category added successfully!', 'success')
        return redirect(url_for('inventory.index'))
    
    return render_template(
        'inventory/add_category.html',
        title='Add Category',
        form=form
    )

@inventory_bp.route('/category/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_category(id):
    category = InventoryCategory.query.get_or_404(id)
    form = InventoryCategoryForm()
    
    if form.validate_on_submit():
        category.name = form.name.data
        category.description = form.description.data
        db.session.commit()
        flash('Category updated successfully!', 'success')
        return redirect(url_for('inventory.index'))
    
    elif request.method == 'GET':
        form.name.data = category.name
        form.description.data = category.description
    
    return render_template(
        'inventory/edit_category.html',
        title='Edit Category',
        form=form,
        category=category
    )

@inventory_bp.route('/category/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_category(id):
    category = InventoryCategory.query.get_or_404(id)
    
    try:
        # Delete all items in this category first
        items_in_category = InventoryItem.query.filter_by(category_id=id).all()
        for item in items_in_category:
            db.session.delete(item)
        
        # Delete the category
        db.session.delete(category)
        db.session.commit()
        flash(f'Categoria "{category.name}" e todos os seus itens foram excluídos com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir categoria: {str(e)}', 'danger')
    
    return redirect(url_for('inventory.index'))

@inventory_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_item():
    form = InventoryItemForm()
    
    if form.validate_on_submit():
        item = InventoryItem(
            name=form.name.data,
            description=form.description.data,
            category_id=form.category_id.data,
            unit=form.unit.data,
            quantity=form.quantity.data,
            par_level=form.par_level.data,
            cost_per_unit=form.cost_per_unit.data,
            created_by=current_user.id
        )
        db.session.add(item)
        db.session.commit()
        flash('Inventory item added successfully!', 'success')
        return redirect(url_for('inventory.index'))
    
    return render_template(
        'inventory/add.html',
        title='Add Inventory Item',
        form=form
    )

@inventory_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_item(id):
    item = InventoryItem.query.get_or_404(id)
    form = InventoryItemForm()
    
    if form.validate_on_submit():
        item.name = form.name.data
        item.description = form.description.data
        item.category_id = form.category_id.data
        item.unit = form.unit.data
        item.quantity = form.quantity.data
        item.par_level = form.par_level.data
        item.cost_per_unit = form.cost_per_unit.data
        db.session.commit()
        flash('Inventory item updated successfully!', 'success')
        return redirect(url_for('inventory.index'))
    
    elif request.method == 'GET':
        form.name.data = item.name
        form.description.data = item.description
        form.category_id.data = item.category_id
        form.unit.data = item.unit
        form.quantity.data = item.quantity
        form.par_level.data = item.par_level
        form.cost_per_unit.data = item.cost_per_unit
    
    return render_template(
        'inventory/edit.html',
        title='Edit Inventory Item',
        form=form,
        item=item
    )

@inventory_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_item(id):
    item = InventoryItem.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    flash('Inventory item deleted successfully!', 'success')
    return redirect(url_for('inventory.index'))

# Recipe routes
@recipes_bp.route('/')
@login_required
@admin_required
def index():
    recipes = Recipe.query.order_by(Recipe.name).all()
    return render_template(
        'recipes/index.html',
        title='Recipes',
        recipes=recipes
    )

@recipes_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_recipe():
    form = RecipeForm()
    
    if form.validate_on_submit():
        recipe = Recipe(
            name=form.name.data,
            description=form.description.data,
            created_by=current_user.id
        )
        db.session.add(recipe)
        db.session.commit()
        flash('Recipe added successfully! Now add ingredients to your recipe.', 'success')
        return redirect(url_for('recipes.edit_recipe', id=recipe.id))
    
    return render_template(
        'recipes/add.html',
        title='Add Recipe',
        form=form
    )

@recipes_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_recipe(id):
    recipe = Recipe.query.get_or_404(id)
    recipe_form = RecipeForm()
    item_form = RecipeItemForm()
    item_form.recipe_id.data = recipe.id
    
    if recipe_form.validate_on_submit():
        recipe.name = recipe_form.name.data
        recipe.description = recipe_form.description.data
        db.session.commit()
        flash('Recipe updated successfully!', 'success')
        return redirect(url_for('recipes.edit_recipe', id=recipe.id))
    
    elif request.method == 'GET':
        recipe_form.name.data = recipe.name
        recipe_form.description.data = recipe.description
    
    return render_template(
        'recipes/edit.html',
        title='Edit Recipe',
        recipe=recipe,
        recipe_form=recipe_form,
        item_form=item_form
    )

@recipes_bp.route('/add_item', methods=['POST'])
@login_required
@admin_required
def add_recipe_item():
    form = RecipeItemForm()
    
    if form.validate_on_submit():
        recipe_item = RecipeItem(
            recipe_id=form.recipe_id.data,
            inventory_item_id=form.inventory_item_id.data,
            quantity=form.quantity.data
        )
        db.session.add(recipe_item)
        db.session.commit()
        flash('Ingredient added to recipe!', 'success')
    else:
        flash('Error adding ingredient to recipe!', 'danger')
        
    return redirect(url_for('recipes.edit_recipe', id=form.recipe_id.data))

@recipes_bp.route('/delete_item/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_recipe_item(id):
    recipe_item = RecipeItem.query.get_or_404(id)
    recipe_id = recipe_item.recipe_id
    db.session.delete(recipe_item)
    db.session.commit()
    flash('Ingredient removed from recipe!', 'success')
    return redirect(url_for('recipes.edit_recipe', id=recipe_id))

@recipes_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_recipe(id):
    recipe = Recipe.query.get_or_404(id)
    db.session.delete(recipe)
    db.session.commit()
    flash('Recipe deleted successfully!', 'success')
    return redirect(url_for('recipes.index'))

# Waste routes
@waste_bp.route('/')
@login_required
@admin_required
def index():
    waste_logs = WasteLog.query.order_by(WasteLog.created_at.desc()).all()
    return render_template(
        'waste/index.html',
        title='Controle de Desperdício',
        waste_logs=waste_logs
    )

@waste_bp.route('/add_waste', methods=['GET', 'POST'])
@login_required
@admin_required
def add_waste():
    form = WasteLogForm()
    
    if form.validate_on_submit():
        try:
            inventory_item = InventoryItem.query.get(form.inventory_item_id.data)
            
            if not inventory_item:
                flash('Item do estoque não encontrado!', 'danger')
                return render_template('waste/add.html', title='Registrar Desperdício', form=form)
            
            # Check if there's enough inventory to waste
            if inventory_item.quantity < form.quantity.data:
                flash(f'Erro: Não é possível desperdiçar mais do que o disponível no estoque. Quantidade atual: {inventory_item.quantity} {inventory_item.unit}', 'danger')
                return render_template('waste/add.html', title='Registrar Desperdício', form=form)
            
            waste_log = WasteLog(
                inventory_item_id=form.inventory_item_id.data,
                quantity=form.quantity.data,
                reason=form.reason.data,
                created_by=current_user.id
            )
            
            # Reduce inventory quantity
            inventory_item.quantity -= form.quantity.data
            
            db.session.add(waste_log)
            db.session.commit()
            flash('Desperdício registrado com sucesso!', 'success')
            return redirect(url_for('waste.index'))
        except Exception as e:
            db.session.rollback()
            print(f"Erro ao registrar desperdício: {str(e)}")
            flash('Erro ao registrar desperdício!', 'danger')
    
    return render_template(
        'waste/add.html',
        title='Registrar Desperdício',
        form=form
    )

@waste_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_waste(id):
    try:
        waste_log = WasteLog.query.get_or_404(id)
        
        # Restore inventory quantity when deleting waste log
        inventory_item = waste_log.inventory_item
        if inventory_item:
            inventory_item.quantity += waste_log.quantity
        
        db.session.delete(waste_log)
        db.session.commit()
        flash('Registro de desperdício excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"Erro ao excluir desperdício: {str(e)}")
        flash('Erro ao excluir registro de desperdício!', 'danger')
    
    return redirect(url_for('waste.index'))

# Finance routes
@finances_bp.route('/sales')
@login_required
def sales():
    # Get all filter parameters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    description = request.args.get('description')
    payment_method = request.args.get('payment_method')
    category = request.args.get('category')
    client_name = request.args.get('client_name')
    user_name = request.args.get('user_name')
    
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Ensure valid per_page values
    if per_page not in [10, 25, 50, 100]:
        per_page = 10
    
    # Base query with eager loading for better performance
    sales_query = Sale.query.join(User, Sale.created_by == User.id).outerjoin(Client, Sale.client_id == Client.id)
    
    # Apply date filters if provided
    start_date_obj = None
    end_date_obj = None
    
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            sales_query = sales_query.filter(Sale.date >= start_date_obj)
        except ValueError:
            start_date = None
    
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            sales_query = sales_query.filter(Sale.date <= end_date_obj)
        except ValueError:
            end_date = None
    
    # Apply additional filters
    if description:
        sales_query = sales_query.filter(Sale.description.ilike(f'%{description}%'))
    
    if payment_method:
        sales_query = sales_query.filter(Sale.payment_method == payment_method)
    
    if category:
        sales_query = sales_query.filter(Sale.category == category)
    
    if client_name:
        sales_query = sales_query.filter(Client.full_name.ilike(f'%{client_name}%'))
    
    if user_name:
        sales_query = sales_query.filter(User.username.ilike(f'%{user_name}%'))
    
    # Order the query
    sales_query = sales_query.order_by(Sale.date.desc(), Sale.created_at.desc(), Sale.id.desc())
    
    # Get total count first (more efficient)
    total_sales_count = sales_query.count()
    
    # Get paginated sales for display
    sales = sales_query.limit(per_page).offset((page - 1) * per_page).all()
    
    # Calculate filtered total efficiently using database aggregation
    # Use the same query filters but sum the amounts
    filtered_total_query = Sale.query.join(User, Sale.created_by == User.id).outerjoin(Client, Sale.client_id == Client.id)
    
    if start_date_obj:
        filtered_total_query = filtered_total_query.filter(Sale.date >= start_date_obj)
    if end_date_obj:
        filtered_total_query = filtered_total_query.filter(Sale.date <= end_date_obj)
    if description:
        filtered_total_query = filtered_total_query.filter(Sale.description.ilike(f'%{description}%'))
    if payment_method:
        filtered_total_query = filtered_total_query.filter(Sale.payment_method == payment_method)
    if category:
        filtered_total_query = filtered_total_query.filter(Sale.category == category)
    if client_name:
        filtered_total_query = filtered_total_query.filter(Client.full_name.ilike(f'%{client_name}%'))
    if user_name:
        filtered_total_query = filtered_total_query.filter(User.username.ilike(f'%{user_name}%'))
    
    filtered_total = filtered_total_query.with_entities(func.sum(Sale.amount)).scalar() or 0
    
    # Calculate today's totals efficiently using database aggregation
    today = datetime.now().date()
    today_sales_total = Sale.query.filter(Sale.date == today).with_entities(func.sum(Sale.amount)).scalar() or 0
    today_expenses_total = Expense.query.filter(Expense.date == today).with_entities(func.sum(Expense.amount)).scalar() or 0
    
    # Calculate pizza counts efficiently using database queries
    pizza_count_today = 0
    pizza_count_filtered = 0
    
    try:
        # Get pizza products once
        pizza_products = Product.query.filter(Product.name.ilike('%pizza%')).with_entities(Product.id).all()
        pizza_product_ids = [p.id for p in pizza_products]
        
        if pizza_product_ids:
            # Count pizzas for today
            pizza_count_today = db.session.query(func.sum(SaleItem.quantity)).join(Sale).filter(
                Sale.date == today,
                SaleItem.product_id.in_(pizza_product_ids)
            ).scalar() or 0
            
            # Count pizzas for filtered results using the same filters
            pizza_query = db.session.query(func.sum(SaleItem.quantity)).join(Sale).join(User, Sale.created_by == User.id).outerjoin(Client, Sale.client_id == Client.id).filter(
                SaleItem.product_id.in_(pizza_product_ids)
            )
            
            if start_date_obj:
                pizza_query = pizza_query.filter(Sale.date >= start_date_obj)
            if end_date_obj:
                pizza_query = pizza_query.filter(Sale.date <= end_date_obj)
            if description:
                pizza_query = pizza_query.filter(Sale.description.ilike(f'%{description}%'))
            if payment_method:
                pizza_query = pizza_query.filter(Sale.payment_method == payment_method)
            if category:
                pizza_query = pizza_query.filter(Sale.category == category)
            if client_name:
                pizza_query = pizza_query.filter(Client.full_name.ilike(f'%{client_name}%'))
            if user_name:
                pizza_query = pizza_query.filter(User.username.ilike(f'%{user_name}%'))
            
            pizza_count_filtered = pizza_query.scalar() or 0
    except Exception as e:
        print(f"Error counting pizzas: {e}")
        pizza_count_today = 0
        pizza_count_filtered = 0
    
    # Cache these queries for better performance
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    delivery_regions = DeliveryRegion.query.filter_by(is_active=True).order_by(DeliveryRegion.name).all()
    form = SaleForm()
    form.date.data = today
    
    # Get all filtered sales for chart (not paginated)
    chart_sales_query = Sale.query.join(User, Sale.created_by == User.id).outerjoin(Client, Sale.client_id == Client.id)
    
    if start_date_obj:
        chart_sales_query = chart_sales_query.filter(Sale.date >= start_date_obj)
    if end_date_obj:
        chart_sales_query = chart_sales_query.filter(Sale.date <= end_date_obj)
    if description:
        chart_sales_query = chart_sales_query.filter(Sale.description.ilike(f'%{description}%'))
    if payment_method:
        chart_sales_query = chart_sales_query.filter(Sale.payment_method == payment_method)
    if category:
        chart_sales_query = chart_sales_query.filter(Sale.category == category)
    if client_name:
        chart_sales_query = chart_sales_query.filter(Client.full_name.ilike(f'%{client_name}%'))
    if user_name:
        chart_sales_query = chart_sales_query.filter(User.username.ilike(f'%{user_name}%'))
    
    chart_sales = chart_sales_query.order_by(Sale.date.asc()).all()

    return render_template(
        'finances/sales.html',
        title='Gerenciamento de Vendas',
        sales=sales,
        chart_sales=chart_sales,  # All filtered sales for chart
        products=products,
        delivery_regions=delivery_regions,
        today_sales_total=today_sales_total,
        today_expenses_total=today_expenses_total,
        filtered_total=filtered_total,
        pizza_count_today=pizza_count_today,
        pizza_count_filtered=pizza_count_filtered,
        form=form,
        today=today,
        # Filter parameters for template
        start_date=start_date,
        end_date=end_date,
        description=description,
        payment_method=payment_method,
        category=category,
        client_name=client_name,
        user_name=user_name,
        # Pagination data
        page=page,
        per_page=per_page,
        total_sales_count=total_sales_count,
        has_prev=page > 1,
        has_next=page * per_page < total_sales_count,
        prev_page=page - 1 if page > 1 else None,
        next_page=page + 1 if page * per_page < total_sales_count else None
    )

@app.route('/api/clients')
@login_required
def api_clients():
    clients = Client.query.order_by('full_name').all()
    return jsonify([{
        'id': client.id,
        'full_name': client.full_name,
        'phone': client.phone,
        'email': client.email or ''
    } for client in clients])

@finances_bp.route('/add_sale', methods=['POST'])
@login_required
def add_sale():
    form = SaleForm()
    
    if form.validate_on_submit():
        try:
            print(f"Processing sale form data: {form.data}")
            
            # Process client selection
            client_id = None
            if form.client_id.data and isinstance(form.client_id.data, int) and form.client_id.data > 0:
                client_id = form.client_id.data
            print(f"Client ID: {client_id}")
            
            # Process delivery region and fee
            delivery_region_id = None
            delivery_fee = 0.0
            
            if form.category.data == 'Delivery' and form.delivery_region_id.data and form.delivery_region_id.data > 0:
                try:
                    delivery_region = DeliveryRegion.query.get(form.delivery_region_id.data)
                    if delivery_region:
                        delivery_region_id = delivery_region.id
                        delivery_fee = float(delivery_region.fee)
                        print(f"Delivery region: {delivery_region.name}, fee: {delivery_fee}")
                except Exception as e:
                    print(f"Error getting delivery region: {e}")
            
            # Calculate total amount including delivery fee
            try:
                base_amount = float(form.amount.data) if form.amount.data else 0.0
                total_amount = base_amount + delivery_fee
                print(f"Base amount: {base_amount}, delivery fee: {delivery_fee}, total: {total_amount}")
            except (TypeError, ValueError) as e:
                print(f"Error calculating amounts: {e}")
                flash('Erro nos valores monetários!', 'danger')
                return redirect(url_for('finances.sales'))
            
            # Create sale object
            try:
                # Apply discount to total amount
                discount_amount = form.discount.data or 0.0
                final_amount = max(0, total_amount - discount_amount)
                
                sale = Sale(
                    date=form.date.data,
                    amount=final_amount,
                    description=form.description.data or '',
                    category=form.category.data,
                    payment_method=form.payment_method.data,
                    client_id=client_id,
                    delivery_region_id=delivery_region_id,
                    delivery_fee=delivery_fee,
                    discount=discount_amount,
                    created_by=current_user.id
                )
                print(f"Created sale object: {sale}")
                db.session.add(sale)
                db.session.flush()  # Get the sale ID
                print(f"Sale added to session with ID: {sale.id}")
            except Exception as e:
                print(f"Error creating sale object: {e}")
                db.session.rollback()
                flash('Erro ao criar venda!', 'danger')
                return redirect(url_for('finances.sales'))
            
            # Process selected products
            selected_products_json = request.form.get('selected_products', '[]')
            try:
                import json
                selected_products = json.loads(selected_products_json)
                
                for product_data in selected_products:
                    product_id = int(product_data['id'])
                    quantity = int(product_data['quantity'])
                    unit_price = float(product_data['unitPrice'])
                    total_price = float(product_data['totalPrice'])
                    
                    sale_item = SaleItem(
                        sale_id=sale.id,
                        product_id=product_id,
                        quantity=quantity,
                        unit_price=unit_price,
                        total_price=total_price
                    )
                    db.session.add(sale_item)
                    
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                print(f"Erro ao processar produtos: {e}")
            
            db.session.commit()
            
            # Display success message with delivery fee info
            success_msg = 'Venda registrada com sucesso!'
            if delivery_fee > 0:
                success_msg += f' Taxa de entrega: R$ {delivery_fee:.2f}'
            flash(success_msg, 'success')
            
            print(f"Venda salva: {sale.amount} - {sale.category} - {sale.date}")
            if delivery_fee > 0:
                print(f"Taxa de entrega: R$ {delivery_fee:.2f}")
                
        except Exception as e:
            db.session.rollback()
            print(f"Erro ao salvar venda: {str(e)}")
            flash('Erro ao registrar venda!', 'danger')
    else:
        print(f"Formulário inválido: {form.errors}")
        flash('Erro ao registrar venda! Verifique os dados.', 'danger')
        
    return redirect(url_for('finances.sales'))

@finances_bp.route('/api/sale/<int:sale_id>/products')
@login_required
def get_sale_products(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    products = []
    
    for item in sale.sale_items:
        products.append({
            'product_id': item.product_id,
            'product_name': item.product.name,
            'unit_price': float(item.unit_price),
            'quantity': item.quantity,
            'total_price': float(item.total_price)
        })
    
    return jsonify({'products': products})

@finances_bp.route('/edit_sale/<int:id>', methods=['POST'])
@login_required
def edit_sale(id):
    sale = Sale.query.get_or_404(id)
    
    try:
        # Get form data
        date = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date()
        amount = float(request.form.get('amount', 0))
        discount = float(request.form.get('discount', 0))
        category = request.form.get('category')
        payment_method = request.form.get('payment_method')
        description = request.form.get('description', '')
        delivery_region_id = request.form.get('delivery_region_id')
        products_json = request.form.get('products')
        
        # Update sale basic info
        sale.date = date
        sale.amount = amount
        sale.discount = discount
        sale.category = category
        sale.payment_method = payment_method
        sale.description = description
        
        # Handle delivery region
        if category == 'Delivery' and delivery_region_id:
            sale.delivery_region_id = int(delivery_region_id)
            delivery_region = DeliveryRegion.query.get(int(delivery_region_id))
            if delivery_region:
                sale.delivery_fee = delivery_region.fee
        else:
            sale.delivery_region_id = None
            sale.delivery_fee = 0.0
        
        # Handle products if provided
        if products_json:
            import json
            products = json.loads(products_json)
            
            # Remove existing sale items
            SaleItem.query.filter_by(sale_id=sale.id).delete()
            
            # Add new sale items
            for product_data in products:
                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=product_data['product_id'],
                    quantity=product_data['quantity'],
                    unit_price=product_data['unit_price'],
                    total_price=product_data['total_price']
                )
                db.session.add(sale_item)
        
        db.session.commit()
        flash('Venda editada com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash('Erro ao editar venda!', 'danger')
        print(f"Erro ao editar venda: {str(e)}")
    
    return redirect(url_for('finances.sales'))

@finances_bp.route('/delete_sale/<int:id>', methods=['POST'])
@login_required
def delete_sale(id):
    sale = Sale.query.get_or_404(id)
    
    # Check if there's an online order referencing this sale
    from models import OnlineOrder
    online_order = OnlineOrder.query.filter_by(sale_id=id).first()
    if online_order:
        # Nullify the sale_id in the online order before deleting the sale
        online_order.sale_id = None
    
    db.session.delete(sale)
    db.session.commit()
    flash('Sale deleted successfully!', 'success')
    return redirect(url_for('finances.sales'))

@finances_bp.route('/expenses')
@login_required
@admin_required
def expenses():
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Ensure valid per_page values
    if per_page not in [10, 25, 50, 100]:
        per_page = 10
    
    # Get expenses query with optimized ordering
    expenses_query = Expense.query.order_by(Expense.date.desc(), Expense.created_at.desc())
    
    # Get total count first (more efficient)
    total_expenses_count = expenses_query.count()
    
    # Get paginated expenses for display
    expenses = expenses_query.limit(per_page).offset((page - 1) * per_page).all()
    
    # Get all expenses for summary calculations
    all_expenses = expenses_query.all()
    
    form = ExpenseForm()
    today = datetime.now()
    form.date.data = datetime.now().date()
    
    return render_template(
        'finances/expenses.html',
        title='Gerenciamento de Despesas',
        expenses=expenses,
        all_expenses=all_expenses,  # For summary calculations
        form=form,
        today=today,
        # Pagination data
        page=page,
        per_page=per_page,
        total_expenses_count=total_expenses_count,
        has_prev=page > 1,
        has_next=page * per_page < total_expenses_count,
        prev_page=page - 1 if page > 1 else None,
        next_page=page + 1 if page * per_page < total_expenses_count else None
    )

@finances_bp.route('/add_expense', methods=['POST'])
@login_required
@admin_required
def add_expense():
    form = ExpenseForm()
    
    if form.validate_on_submit():
        try:
            expense = Expense(
                date=form.date.data,
                amount=form.amount.data,
                description=form.description.data,
                category=form.category.data,
                created_by=current_user.id
            )
            db.session.add(expense)
            db.session.commit()
            flash('Despesa registrada com sucesso!', 'success')
            print(f"Despesa salva: {expense.amount} - {expense.category} - {expense.date}")
        except Exception as e:
            db.session.rollback()
            print(f"Erro ao salvar despesa: {str(e)}")
            flash('Erro ao registrar despesa!', 'danger')
    else:
        print(f"Formulário inválido: {form.errors}")
        flash('Erro ao registrar despesa! Verifique os dados.', 'danger')
        
    return redirect(url_for('finances.expenses'))

@finances_bp.route('/delete_expense/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_expense(id):
    expense = Expense.query.get_or_404(id)
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted successfully!', 'success')
    return redirect(url_for('finances.expenses'))

@finances_bp.route('/print_receipt/<int:sale_id>')
@login_required
def print_receipt(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    return render_template(
        'finances/print_receipt.html',
        sale=sale,
        title='Comanda de Venda'
    )

# Report routes
@reports_bp.route('/inventory')
@login_required
@admin_required
def inventory():
    categories = InventoryCategory.query.all()
    items = InventoryItem.query.all()
    total_value = calculate_total_inventory_value()
    low_stock_items = get_low_stock_items()
    
    category_values = {}
    for category in categories:
        category_items = InventoryItem.query.filter_by(category_id=category.id).all()
        category_values[category.name] = sum(item.quantity * item.cost_per_unit for item in category_items)
    
    return render_template(
        'reports/inventory.html',
        title='Relatório de Estoque',
        categories=categories,
        items=items,
        total_value=total_value,
        low_stock_items=low_stock_items,
        category_values=category_values,
        now=datetime.now
    )

@reports_bp.route('/sales', methods=['GET', 'POST'])
@login_required
@admin_required
def sales():
    form = DateRangeForm()
    
    if form.validate_on_submit():
        start_date = form.start_date.data
        end_date = form.end_date.data
    else:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=30)
        form.start_date.data = start_date
        form.end_date.data = end_date
    
    # Get sales data
    sales = Sale.query.filter(Sale.date.between(start_date, end_date)).order_by(Sale.date).all()
    
    # Calculate totals
    total_sales = sum(sale.amount for sale in sales)
    
    # Calculate sales by category
    sales_by_category = db.session.query(
        Sale.category,
        func.sum(Sale.amount).label('total')
    ).filter(Sale.date.between(start_date, end_date)).group_by(Sale.category).all()
    
    # Sales by date
    sales_by_date = db.session.query(
        func.date(Sale.date).label('date'),
        func.sum(Sale.amount).label('total')
    ).filter(Sale.date.between(start_date, end_date)).group_by(func.date(Sale.date)).all()
    
    # Prepare chart data
    dates = [str(data.date) for data in sales_by_date]
    amounts = [float(data.total) for data in sales_by_date]
    
    return render_template(
        'reports/sales.html',
        title='Sales Report',
        form=form,
        sales=sales,
        total_sales=total_sales,
        sales_by_category=sales_by_category,
        dates=dates,
        amounts=amounts,
        start_date=start_date,
        end_date=end_date
    )

@reports_bp.route('/waste', methods=['GET', 'POST'])
@login_required
@admin_required
def waste():
    form = DateRangeForm()
    
    if form.validate_on_submit():
        start_date = form.start_date.data
        end_date = form.end_date.data
    else:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=30)
        form.start_date.data = start_date
        form.end_date.data = end_date
    
    # Convert dates to datetime for comparison with created_at
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    # Get waste data
    waste_logs = WasteLog.query.filter(
        WasteLog.created_at.between(start_datetime, end_datetime)
    ).order_by(WasteLog.created_at).all()
    
    # Calculate totals
    total_waste_cost = sum(log.cost for log in waste_logs)
    
    # Calculate waste by reason
    waste_by_reason = {}
    for log in waste_logs:
        if log.reason not in waste_by_reason:
            waste_by_reason[log.reason] = 0
        waste_by_reason[log.reason] += log.cost
    
    # Calculate waste by item
    waste_by_item = {}
    for log in waste_logs:
        item_name = log.inventory_item.name
        if item_name not in waste_by_item:
            waste_by_item[item_name] = 0
        waste_by_item[item_name] += log.cost
    
    # Prepare chart data
    reasons = list(waste_by_reason.keys())
    reason_amounts = list(waste_by_reason.values())
    
    items = list(waste_by_item.keys())
    item_amounts = list(waste_by_item.values())
    
    return render_template(
        'reports/waste.html',
        title='Waste Report',
        form=form,
        waste_logs=waste_logs,
        total_waste_cost=total_waste_cost,
        waste_by_reason=waste_by_reason,
        waste_by_item=waste_by_item,
        reasons=reasons,
        reason_amounts=reason_amounts,
        items=items,
        item_amounts=item_amounts,
        start_date=start_date,
        end_date=end_date
    )

@reports_bp.route('/profit_loss', methods=['GET', 'POST'])
@login_required
@admin_required
def profit_loss():
    form = DateRangeForm()
    
    if form.validate_on_submit():
        start_date = form.start_date.data
        end_date = form.end_date.data
    else:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=30)
        form.start_date.data = start_date
        form.end_date.data = end_date
    
    # Get sales data
    sales = Sale.query.filter(Sale.date.between(start_date, end_date)).all()
    total_sales = sum(sale.amount for sale in sales)
    
    # Get expense data
    expenses = Expense.query.filter(Expense.date.between(start_date, end_date)).all()
    total_expenses = sum(expense.amount for expense in expenses)
    
    # Calculate profit/loss
    profit_loss = total_sales - total_expenses
    
    # Calculate expense breakdown by category
    expenses_by_category = db.session.query(
        Expense.category,
        func.sum(Expense.amount).label('total')
    ).filter(Expense.date.between(start_date, end_date)).group_by(Expense.category).all()
    
    # Prepare chart data
    categories = [category.category for category in expenses_by_category]
    category_amounts = [float(category.total) for category in expenses_by_category]
    
    # Calculate profit margin
    profit_margin = (profit_loss / total_sales * 100) if total_sales > 0 else 0
    
    return render_template(
        'reports/profit_loss.html',
        title='Relatório de Lucros & Perdas',
        form=form,
        sales=sales,
        expenses=expenses,
        total_sales=total_sales,
        total_expenses=total_expenses,
        profit_loss=profit_loss,
        profit_margin=profit_margin,
        expenses_by_category=expenses_by_category,
        categories=categories,
        category_amounts=category_amounts,
        today=datetime.now(),
        timedelta=timedelta,
        start_date=start_date,
        end_date=end_date
    )

# Client Management Routes
@clients_bp.route('/')
@login_required
def index():
    clients = Client.query.order_by(Client.full_name).all()
    return render_template(
        'clients/index.html',
        title='Gerenciar Clientes',
        clients=clients
    )

@clients_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_client():
    form = ClientForm()
    
    if form.validate_on_submit():
        from datetime import datetime
        # Converte a data do formato DD/MM/YYYY para objeto date se fornecida
        birth_date_obj = None
        if form.birth_date.data and form.birth_date.data.strip():
            birth_date_obj = datetime.strptime(form.birth_date.data, '%d/%m/%Y').date()
        
        client = Client(
            full_name=form.full_name.data,
            birth_date=birth_date_obj,
            phone=form.phone.data,
            address=form.address.data,
            email=form.email.data,
            created_by=current_user.id
        )
        db.session.add(client)
        db.session.commit()
        flash(f'Cliente "{client.full_name}" foi cadastrado com sucesso!', 'success')
        return redirect(url_for('clients.index'))
    
    return render_template(
        'clients/add.html',
        title='Adicionar Cliente',
        form=form
    )

@clients_bp.route('/add_client_ajax', methods=['POST'])
@login_required
def add_client_ajax():
    try:
        # Get form data
        full_name = request.form.get('full_name', '').strip()
        birth_date_str = request.form.get('birth_date', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        email = request.form.get('email', '').strip()
        
        # Validate required fields
        if not full_name or not phone or not address:
            return jsonify({
                'success': False,
                'message': 'Todos os campos obrigatórios devem ser preenchidos.'
            })
        
        # Validate name length
        if len(full_name) > 128:
            return jsonify({
                'success': False,
                'message': 'Nome muito longo (máximo 128 caracteres).'
            })
        
        # Validate phone length
        if len(phone) > 20:
            return jsonify({
                'success': False,
                'message': 'Telefone muito longo (máximo 20 caracteres).'
            })
        
        # Validate address length
        if len(address) > 256:
            return jsonify({
                'success': False,
                'message': 'Endereço muito longo (máximo 256 caracteres).'
            })
        
        # Validate email if provided
        if email and len(email) > 120:
            return jsonify({
                'success': False,
                'message': 'E-mail muito longo (máximo 120 caracteres).'
            })
        
        # Parse and validate birth date if provided
        birth_date = None
        if birth_date_str and birth_date_str.strip():
            try:
                from datetime import datetime
                birth_date = datetime.strptime(birth_date_str, '%d/%m/%Y').date()
                
                # Validate birth date range
                today = datetime.now().date()
                min_date = datetime(1900, 1, 1).date()
                
                if birth_date > today:
                    return jsonify({
                        'success': False,
                        'message': 'Data de nascimento não pode ser no futuro.'
                    })
                
                if birth_date < min_date:
                    return jsonify({
                        'success': False,
                        'message': 'Data de nascimento muito antiga.'
                    })
            except ValueError:
                return jsonify({
                    'success': False,
                    'message': 'Data de nascimento inválida. Use o formato DD/MM/AAAA.'
                })
        
        # Check if client already exists (by phone)
        existing_client = Client.query.filter_by(phone=phone).first()
        if existing_client:
            return jsonify({
                'success': False,
                'message': 'Já existe um cliente cadastrado com este telefone.'
            })
        
        # Create new client
        client = Client(
            full_name=full_name,
            birth_date=birth_date,
            phone=phone,
            address=address,
            email=email if email else None,
            created_by=current_user.id
        )
        
        db.session.add(client)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Cliente cadastrado com sucesso!',
            'client': {
                'id': client.id,
                'full_name': client.full_name,
                'phone': client.phone,
                'email': client.email or ''
            }
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error in add_client_ajax: {e}")
        return jsonify({
            'success': False,
            'message': 'Erro interno do servidor. Tente novamente.'
        })

@clients_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_client(id):
    client = Client.query.get_or_404(id)
    form = ClientForm()
    form.client_id = id  # For validation
    
    if form.validate_on_submit():
        from datetime import datetime
        # Converte a data do formato DD/MM/YYYY para objeto date se fornecida
        birth_date_obj = None
        if form.birth_date.data and form.birth_date.data.strip():
            birth_date_obj = datetime.strptime(form.birth_date.data, '%d/%m/%Y').date()
        
        client.full_name = form.full_name.data
        client.birth_date = birth_date_obj
        client.phone = form.phone.data
        client.address = form.address.data
        client.email = form.email.data
        db.session.commit()
        flash(f'Cliente "{client.full_name}" foi atualizado com sucesso!', 'success')
        return redirect(url_for('clients.index'))
    
    elif request.method == 'GET':
        form.full_name.data = client.full_name
        # Converte a data para o formato DD/MM/YYYY para exibição se existir
        form.birth_date.data = client.birth_date.strftime('%d/%m/%Y') if client.birth_date else ''
        form.phone.data = client.phone
        form.address.data = client.address
        form.email.data = client.email
    
    return render_template(
        'clients/edit.html',
        title='Editar Cliente',
        form=form,
        client=client
    )

@clients_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_client(id):
    client = Client.query.get_or_404(id)
    
    try:
        # Check if client has any sales
        if client.sales:
            flash(f'Não é possível excluir o cliente "{client.full_name}" pois ele possui vendas associadas.', 'warning')
        else:
            db.session.delete(client)
            db.session.commit()
            flash(f'Cliente "{client.full_name}" foi excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir cliente: {str(e)}', 'danger')
    
    return redirect(url_for('clients.index'))

@clients_bp.route('/api/client/<int:client_id>/purchase-history')
@login_required
def get_client_purchase_history(client_id):
    client = Client.query.get_or_404(client_id)
    
    # Get all sales for this client
    sales = Sale.query.filter_by(client_id=client_id).order_by(Sale.date.desc()).all()
    
    if not sales:
        return jsonify({
            'purchases': [],
            'summary': {
                'total_sales': 0,
                'total_amount': 0,
                'unique_products': 0,
                'average_order': 0
            },
            'product_summary': []
        })
    
    # Calculate summary statistics
    total_sales = len(sales)
    total_amount = sum(sale.amount for sale in sales)
    average_order = total_amount / total_sales if total_sales > 0 else 0
    
    # Aggregate product data
    product_data = {}
    purchases = []
    
    for sale in sales:
        sale_products = []
        for item in sale.sale_items:
            product_id = item.product_id
            product_name = item.product.name
            
            # Add to sale products list
            sale_products.append({
                'name': product_name,
                'quantity': item.quantity
            })
            
            # Aggregate in product data
            if product_id not in product_data:
                product_data[product_id] = {
                    'product_name': product_name,
                    'total_quantity': 0,
                    'total_amount': 0,
                    'last_purchase': sale.date
                }
            
            product_data[product_id]['total_quantity'] += item.quantity
            product_data[product_id]['total_amount'] += item.total_price
            
            # Update last purchase date if this sale is more recent
            if sale.date > product_data[product_id]['last_purchase']:
                product_data[product_id]['last_purchase'] = sale.date
        
        purchases.append({
            'date': sale.date.isoformat(),
            'amount': float(sale.amount),
            'category': sale.category,
            'payment_method': sale.payment_method,
            'products': sale_products
        })
    
    # Convert product data to list and sort by total amount
    product_summary = list(product_data.values())
    product_summary.sort(key=lambda x: x['total_amount'], reverse=True)
    
    # Convert dates to ISO format for JSON serialization
    for product in product_summary:
        product['last_purchase'] = product['last_purchase'].isoformat()
        product['total_amount'] = float(product['total_amount'])
    
    unique_products = len(product_data)
    
    return jsonify({
        'purchases': purchases,
        'summary': {
            'total_sales': total_sales,
            'total_amount': float(total_amount),
            'unique_products': unique_products,
            'average_order': float(average_order)
        },
        'product_summary': product_summary
    })

# Products Blueprint
products_bp = Blueprint('products', __name__, url_prefix='/products')

@products_bp.route('/')
@login_required
def index():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    categories = ProductCategory.query.filter_by(is_active=True).order_by(ProductCategory.display_order, ProductCategory.name).all()
    return render_template('products/index.html', products=products, categories=categories)

@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    form = ProductForm()
    
    if form.validate_on_submit():
        try:
            product = Product(
                name=form.name.data,
                description=form.description.data,
                price=form.price.data,
                category_id=form.category_id.data,
                image_url=form.image_url.data if form.image_url.data else None,
                created_by=current_user.id
            )
            db.session.add(product)
            db.session.commit()
            flash(f'Produto "{product.name}" adicionado com sucesso!', 'success')
            return redirect(url_for('products.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar produto: {str(e)}', 'danger')
    
    return render_template('products/add.html', form=form)

@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    form = ProductForm(obj=product)
    form.product_id = product.id
    
    if form.validate_on_submit():
        try:
            product.name = form.name.data
            product.description = form.description.data
            product.price = form.price.data
            product.category_id = form.category_id.data
            product.image_url = form.image_url.data if form.image_url.data else None
            db.session.commit()
            flash(f'Produto "{product.name}" atualizado com sucesso!', 'success')
            return redirect(url_for('products.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar produto: {str(e)}', 'danger')
    
    return render_template('products/edit.html', form=form, product=product)

@products_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    
    try:
        # Check if product has any sale items
        if product.sale_items:
            flash(f'Não é possível excluir o produto "{product.name}" pois ele possui vendas associadas.', 'warning')
        else:
            product.is_active = False  # Soft delete
            db.session.commit()
            flash(f'Produto "{product.name}" foi removido com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao remover produto: {str(e)}', 'danger')
    
    return redirect(url_for('products.index'))

@products_bp.route('/api/active')
@login_required
def get_active_products():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return jsonify([{
        'id': product.id,
        'name': product.name,
        'price': float(product.price)
    } for product in products])

# Product Categories routes
@products_bp.route('/categories')
@login_required
@admin_required
def categories():
    from models import ProductCategory
    categories = ProductCategory.query.filter_by(is_active=True).order_by(ProductCategory.display_order, ProductCategory.name).all()
    return render_template('products/categories.html', categories=categories)

@products_bp.route('/categories/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_category():
    from models import ProductCategory
    from forms import ProductCategoryForm
    form = ProductCategoryForm()
    
    if form.validate_on_submit():
        try:
            category = ProductCategory(
                name=form.name.data,
                description=form.description.data,
                display_order=form.display_order.data if form.display_order.data else 0
            )
            db.session.add(category)
            db.session.commit()
            flash(f'Categoria "{category.name}" adicionada com sucesso!', 'success')
            return redirect(url_for('products.categories'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar categoria: {str(e)}', 'danger')
    
    return render_template('products/add_category.html', form=form)

@products_bp.route('/categories/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_category(id):
    from models import ProductCategory
    from forms import ProductCategoryForm
    category = ProductCategory.query.get_or_404(id)
    form = ProductCategoryForm(obj=category)
    form.category_id = category.id
    
    if form.validate_on_submit():
        try:
            category.name = form.name.data
            category.description = form.description.data
            category.display_order = form.display_order.data if form.display_order.data else 0
            db.session.commit()
            flash(f'Categoria "{category.name}" atualizada com sucesso!', 'success')
            return redirect(url_for('products.categories'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar categoria: {str(e)}', 'danger')
    
    return render_template('products/edit_category.html', form=form, category=category)

@products_bp.route('/categories/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_category(id):
    from models import ProductCategory
    category = ProductCategory.query.get_or_404(id)
    
    try:
        # Check if category has any products
        if category.products:
            flash(f'Não é possível excluir a categoria "{category.name}" pois ela possui produtos associados.', 'warning')
        else:
            category.is_active = False  # Soft delete
            db.session.commit()
            flash(f'Categoria "{category.name}" foi removida com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao remover categoria: {str(e)}', 'danger')
    
    return redirect(url_for('products.categories'))
