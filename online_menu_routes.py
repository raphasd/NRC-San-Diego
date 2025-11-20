from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from models import Product, DeliveryRegion, OnlineOrder, OnlineOrderItem, Client, Sale, SaleItem, User
from app import db
from datetime import datetime
import random
import string

menu_bp = Blueprint('menu', __name__, url_prefix='/menu')

def generate_order_number():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = ''.join(random.choices(string.digits, k=4))
    return f'WEB{timestamp}{random_suffix}'


@menu_bp.route('/')
def index():
    from models import ProductCategory
    active_products = Product.query.filter_by(is_active=True).join(ProductCategory).order_by(ProductCategory.display_order, ProductCategory.name, Product.name).all()
    delivery_regions = DeliveryRegion.query.filter_by(is_active=True).order_by(DeliveryRegion.name).all()
    
    # Organize products by category
    products_by_category = {}
    for product in active_products:
        if product.product_category:
            category_name = product.product_category.name
            if category_name not in products_by_category:
                products_by_category[category_name] = []
            products_by_category[category_name].append(product)
    
    cart_count = 0
    if 'cart' in session:
        cart_count = sum(item['quantity'] for item in session['cart'])
    
    return render_template('menu/index.html', 
                         products_by_category=products_by_category,
                         delivery_regions=delivery_regions,
                         cart_count=cart_count)


@menu_bp.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    delivery_regions = DeliveryRegion.query.filter_by(is_active=True).order_by(DeliveryRegion.name).all()
    
    products_dict = {}
    if cart_items:
        product_ids = [item['product_id'] for item in cart_items]
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        products_dict = {p.id: p for p in products}
    
    subtotal = sum(item['quantity'] * item['price'] for item in cart_items)
    selected_region_id = session.get('delivery_region_id')
    delivery_fee = 0.0
    
    if selected_region_id:
        region = DeliveryRegion.query.get(selected_region_id)
        if region:
            delivery_fee = region.fee
    
    total = subtotal + delivery_fee
    
    return render_template('menu/cart.html',
                         cart_items=cart_items,
                         products=products_dict,
                         delivery_regions=delivery_regions,
                         subtotal=subtotal,
                         delivery_fee=delivery_fee,
                         total=total,
                         selected_region_id=selected_region_id)


@menu_bp.route('/checkout')
def checkout():
    cart_items = session.get('cart', [])
    
    if not cart_items:
        flash('Seu carrinho está vazio.', 'warning')
        return redirect(url_for('menu.index'))
    
    products_dict = {}
    if cart_items:
        product_ids = [item['product_id'] for item in cart_items]
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        products_dict = {p.id: p for p in products}
    
    subtotal = sum(item['quantity'] * item['price'] for item in cart_items)
    selected_region_id = session.get('delivery_region_id')
    delivery_fee = 0.0
    region_name = None
    
    if selected_region_id:
        region = DeliveryRegion.query.get(selected_region_id)
        if region:
            delivery_fee = region.fee
            region_name = region.name
    
    total = subtotal + delivery_fee
    
    payment_methods = ['Dinheiro', 'Cartão de Débito', 'Cartão de Crédito', 'PIX']
    
    return render_template('menu/checkout.html',
                         cart_items=cart_items,
                         products=products_dict,
                         subtotal=subtotal,
                         delivery_fee=delivery_fee,
                         total=total,
                         region_name=region_name,
                         payment_methods=payment_methods)


@menu_bp.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)
        
        product = Product.query.get(product_id)
        if not product or not product.is_active:
            return jsonify({'success': False, 'message': 'Produto não encontrado'}), 404
        
        if 'cart' not in session:
            session['cart'] = []
        
        cart = session['cart']
        
        existing_item = next((item for item in cart if item['product_id'] == product_id), None)
        
        if existing_item:
            existing_item['quantity'] += quantity
        else:
            cart.append({
                'product_id': product_id,
                'name': product.name,
                'price': product.price,
                'quantity': quantity
            })
        
        session['cart'] = cart
        session.modified = True
        
        cart_count = sum(item['quantity'] for item in cart)
        
        return jsonify({
            'success': True,
            'message': f'{product.name} adicionado ao carrinho',
            'cart_count': cart_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@menu_bp.route('/api/cart/update', methods=['POST'])
def update_cart():
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        quantity = data.get('quantity', 0)
        
        if 'cart' not in session:
            return jsonify({'success': False, 'message': 'Carrinho vazio'}), 400
        
        cart = session['cart']
        
        if quantity <= 0:
            cart = [item for item in cart if item['product_id'] != product_id]
        else:
            for item in cart:
                if item['product_id'] == product_id:
                    item['quantity'] = quantity
                    break
        
        session['cart'] = cart
        session.modified = True
        
        subtotal = sum(item['quantity'] * item['price'] for item in cart)
        cart_count = sum(item['quantity'] for item in cart)
        
        delivery_fee = 0.0
        selected_region_id = session.get('delivery_region_id')
        if selected_region_id:
            region = DeliveryRegion.query.get(selected_region_id)
            if region:
                delivery_fee = region.fee
        
        total = subtotal + delivery_fee
        
        return jsonify({
            'success': True,
            'subtotal': subtotal,
            'delivery_fee': delivery_fee,
            'total': total,
            'cart_count': cart_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@menu_bp.route('/api/cart/set-delivery-region', methods=['POST'])
def set_delivery_region():
    try:
        data = request.get_json()
        region_id = data.get('region_id')
        
        if region_id:
            region = DeliveryRegion.query.get(region_id)
            if not region or not region.is_active:
                return jsonify({'success': False, 'message': 'Região de entrega inválida'}), 400
            
            session['delivery_region_id'] = region_id
            session.modified = True
            delivery_fee = region.fee
        else:
            session.pop('delivery_region_id', None)
            session.modified = True
            delivery_fee = 0.0
        
        cart = session.get('cart', [])
        subtotal = sum(item['quantity'] * item['price'] for item in cart)
        total = subtotal + delivery_fee
        
        return jsonify({
            'success': True,
            'delivery_fee': delivery_fee,
            'total': total
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@menu_bp.route('/api/order/submit', methods=['POST'])
def submit_order():
    try:
        cart = session.get('cart', [])
        
        if not cart:
            return jsonify({'success': False, 'message': 'Carrinho vazio'}), 400
        
        customer_name = request.form.get('customer_name', '').strip()
        customer_phone = request.form.get('customer_phone', '').strip()
        customer_email = request.form.get('customer_email', '').strip()
        customer_address = request.form.get('customer_address', '').strip()
        payment_method = request.form.get('payment_method', 'Dinheiro')
        notes = request.form.get('notes', '').strip()
        
        if not all([customer_name, customer_phone, customer_address]):
            return jsonify({'success': False, 'message': 'Por favor, preencha todos os campos obrigatórios'}), 400
        
        subtotal = sum(item['quantity'] * item['price'] for item in cart)
        delivery_fee = 0.0
        delivery_region_id = session.get('delivery_region_id')
        
        if delivery_region_id:
            region = DeliveryRegion.query.get(delivery_region_id)
            if region:
                delivery_fee = region.fee
        
        total = subtotal + delivery_fee
        
        order_number = generate_order_number()
        
        admin_user = User.query.filter_by(is_admin=True).first()
        if not admin_user:
            admin_user = User.query.first()
        
        if not admin_user:
            return jsonify({'success': False, 'message': 'Erro interno: nenhum usuário disponível'}), 500
        
        existing_client = Client.query.filter_by(phone=customer_phone).first()
        
        if existing_client:
            client = existing_client
            if client.full_name != customer_name or client.address != customer_address:
                client.full_name = customer_name
                client.address = customer_address
                if customer_email:
                    client.email = customer_email
        else:
            client = Client(
                full_name=customer_name,
                phone=customer_phone,
                email=customer_email if customer_email else None,
                address=customer_address,
                created_by=admin_user.id
            )
            db.session.add(client)
            db.session.flush()
        
        sale_description = f'Pedido Online #{order_number}'
        if notes:
            sale_description += f' - {notes}'
        
        new_sale = Sale(
            date=datetime.now().date(),
            amount=total,
            description=sale_description,
            category='Delivery',
            payment_method=payment_method,
            client_id=client.id,
            delivery_region_id=delivery_region_id,
            delivery_fee=delivery_fee,
            discount=0.0,
            created_by=admin_user.id
        )
        db.session.add(new_sale)
        db.session.flush()
        
        for item in cart:
            sale_item = SaleItem(
                sale_id=new_sale.id,
                product_id=item['product_id'],
                quantity=item['quantity'],
                unit_price=item['price'],
                total_price=item['quantity'] * item['price']
            )
            db.session.add(sale_item)
        
        new_order = OnlineOrder(
            order_number=order_number,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email if customer_email else None,
            customer_address=customer_address,
            delivery_region_id=delivery_region_id,
            payment_method=payment_method,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            discount=0.0,
            total=total,
            status='pending',
            sale_id=new_sale.id,
            client_id=client.id,
            notes=notes if notes else None
        )
        
        db.session.add(new_order)
        db.session.flush()
        
        for item in cart:
            order_item = OnlineOrderItem(
                order_id=new_order.id,
                product_id=item['product_id'],
                quantity=item['quantity'],
                unit_price=item['price'],
                total_price=item['quantity'] * item['price']
            )
            db.session.add(order_item)
        
        db.session.commit()
        
        session.pop('cart', None)
        session.pop('delivery_region_id', None)
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': 'Pedido realizado com sucesso!',
            'order_number': order_number,
            'redirect_url': url_for('menu.order_confirmation', order_number=order_number)
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Erro ao processar pedido: {str(e)}'}), 500


@menu_bp.route('/order-confirmation/<order_number>')
def order_confirmation(order_number):
    order = OnlineOrder.query.filter_by(order_number=order_number).first()
    
    if not order:
        flash('Pedido não encontrado.', 'danger')
        return redirect(url_for('menu.index'))
    
    return render_template('menu/confirmation.html', order=order)
