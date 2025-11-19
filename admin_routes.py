from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps
from werkzeug.security import generate_password_hash

# Create admin blueprint
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Acesso negado. Você não tem permissão para acessar esta área.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def get_db():
    """Get database instance, avoiding circular import"""
    from app import db
    return db

def get_models():
    """Get models, avoiding circular import"""
    from models import User, DeliveryRegion
    return User, DeliveryRegion

@admin_bp.route('/')
@login_required
@admin_required
def panel():
    """Admin panel dashboard"""
    db = get_db()
    User, DeliveryRegion = get_models()
    
    # Get user statistics
    total_users = User.query.count()
    admin_users = User.query.filter_by(is_admin=True).count()
    regular_users = total_users - admin_users
    delivery_regions = DeliveryRegion.query.filter_by(is_active=True).count()
    
    # Get all users for display
    users = User.query.order_by(User.created_at.desc()).all()
    
    return render_template('admin/panel.html',
                         total_users=total_users,
                         admin_users=admin_users,
                         regular_users=regular_users,
                         delivery_regions=delivery_regions,
                         users=users)

@admin_bp.route('/add_user', methods=['POST'])
@login_required
@admin_required
def add_user():
    """Add a new user"""
    try:
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        is_admin = 'is_admin' in request.form
        
        # Validate input
        if not username or not email or not password:
            flash('Todos os campos são obrigatórios.', 'danger')
            return redirect(url_for('admin.panel'))
        
        if password != confirm_password:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('admin.panel'))
        
        if len(password) < 6:
            flash('A senha deve ter pelo menos 6 caracteres.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Check if username already exists
        if User.query.filter_by(username=username).first():
            flash('Nome de usuário já existe.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Check if email already exists
        if User.query.filter_by(email=email).first():
            flash('Email já está em uso.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Create new user
        new_user = User(
            username=username,
            email=email,
            is_admin=is_admin
        )
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        user_type = "administrador" if is_admin else "usuário regular"
        flash(f'Usuário "{username}" criado com sucesso como {user_type}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao criar usuário: {str(e)}', 'danger')
    
    return redirect(url_for('admin.panel'))

@admin_bp.route('/edit_user', methods=['POST'])
@login_required
@admin_required
def edit_user():
    """Edit an existing user"""
    try:
        user_id = request.form.get('user_id')
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        is_admin = 'is_admin' in request.form
        
        if not user_id or not username or not email:
            flash('Dados inválidos.', 'danger')
            return redirect(url_for('admin.panel'))
        
        user = User.query.get(user_id)
        if not user:
            flash('Usuário não encontrado.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Prevent editing yourself
        if user.id == current_user.id:
            flash('Você não pode editar seu próprio usuário.', 'warning')
            return redirect(url_for('admin.panel'))
        
        # Check if username already exists (excluding current user)
        existing_user = User.query.filter(User.username == username, User.id != user_id).first()
        if existing_user:
            flash('Nome de usuário já existe.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Check if email already exists (excluding current user)
        existing_email = User.query.filter(User.email == email, User.id != user_id).first()
        if existing_email:
            flash('Email já está em uso.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Update user data
        user.username = username
        user.email = email
        user.is_admin = is_admin
        
        # Update password if provided
        if password:
            if len(password) < 6:
                flash('A senha deve ter pelo menos 6 caracteres.', 'danger')
                return redirect(url_for('admin.panel'))
            user.set_password(password)
        
        db.session.commit()
        flash(f'Usuário "{username}" atualizado com sucesso.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar usuário: {str(e)}', 'danger')
    
    return redirect(url_for('admin.panel'))

@admin_bp.route('/delete_user', methods=['POST'])
@login_required
@admin_required
def delete_user():
    """Delete a user"""
    try:
        user_id = request.form.get('user_id')
        
        if not user_id:
            flash('ID de usuário inválido.', 'danger')
            return redirect(url_for('admin.panel'))
        
        user = User.query.get(user_id)
        if not user:
            flash('Usuário não encontrado.', 'danger')
            return redirect(url_for('admin.panel'))
        
        # Prevent deleting yourself
        if user.id == current_user.id:
            flash('Você não pode excluir seu próprio usuário.', 'warning')
            return redirect(url_for('admin.panel'))
        
        # Prevent deleting admin users
        if user.is_admin:
            flash('Não é possível excluir usuários administradores.', 'warning')
            return redirect(url_for('admin.panel'))
        
        username = user.username
        db.session.delete(user)
        db.session.commit()
        
        flash(f'Usuário "{username}" excluído com sucesso.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir usuário: {str(e)}', 'danger')
    
    return redirect(url_for('admin.panel'))

@admin_bp.route('/delivery_regions')
@login_required
@admin_required
def delivery_regions():
    """Manage delivery regions"""
    regions = DeliveryRegion.query.order_by(DeliveryRegion.fee).all()
    return render_template('admin/delivery_regions.html', regions=regions)

@admin_bp.route('/add_delivery_region', methods=['POST'])
@login_required
@admin_required
def add_delivery_region():
    """Add a new delivery region"""
    try:
        name = request.form.get('name', '').strip()
        fee = float(request.form.get('fee', 0))
        
        if not name or fee < 0:
            flash('Nome e taxa são obrigatórios e devem ser válidos.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        # Check if region already exists
        if DeliveryRegion.query.filter_by(name=name).first():
            flash('Região já existe.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        new_region = DeliveryRegion(name=name, fee=fee)
        db.session.add(new_region)
        db.session.commit()
        
        flash(f'Região "{name}" adicionada com sucesso.', 'success')
        
    except ValueError:
        flash('Taxa deve ser um valor numérico válido.', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar região: {str(e)}', 'danger')
    
    return redirect(url_for('admin.delivery_regions'))

@admin_bp.route('/edit_delivery_region', methods=['POST'])
@login_required
@admin_required
def edit_delivery_region():
    """Edit a delivery region"""
    try:
        region_id = request.form.get('region_id')
        name = request.form.get('name', '').strip()
        fee = float(request.form.get('fee', 0))
        is_active = 'is_active' in request.form
        
        if not region_id or not name or fee < 0:
            flash('Dados inválidos.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        region = DeliveryRegion.query.get(region_id)
        if not region:
            flash('Região não encontrada.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        # Check if name already exists (excluding current region)
        existing_region = DeliveryRegion.query.filter(
            DeliveryRegion.name == name, 
            DeliveryRegion.id != region_id
        ).first()
        if existing_region:
            flash('Nome da região já existe.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        region.name = name
        region.fee = fee
        region.is_active = is_active
        
        db.session.commit()
        flash(f'Região "{name}" atualizada com sucesso.', 'success')
        
    except ValueError:
        flash('Taxa deve ser um valor numérico válido.', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar região: {str(e)}', 'danger')
    
    return redirect(url_for('admin.delivery_regions'))

@admin_bp.route('/delete_delivery_region', methods=['POST'])
@login_required
@admin_required
def delete_delivery_region():
    """Delete a delivery region"""
    try:
        region_id = request.form.get('region_id')
        
        if not region_id:
            flash('ID de região inválido.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        region = DeliveryRegion.query.get(region_id)
        if not region:
            flash('Região não encontrada.', 'danger')
            return redirect(url_for('admin.delivery_regions'))
        
        # Check if region is being used in sales
        from models import Sale
        sales_using_region = Sale.query.filter_by(delivery_region_id=region_id).count()
        if sales_using_region > 0:
            flash(f'Não é possível excluir a região "{region.name}" pois ela está sendo usada em {sales_using_region} venda(s).', 'warning')
            return redirect(url_for('admin.delivery_regions'))
        
        region_name = region.name
        db.session.delete(region)
        db.session.commit()
        
        flash(f'Região "{region_name}" excluída com sucesso.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir região: {str(e)}', 'danger')
    
    return redirect(url_for('admin.delivery_regions'))

# WhatsApp Bot Management Routes

@admin_bp.route('/whatsapp_bot')
@login_required
@admin_required
def whatsapp_bot():
    """WhatsApp bot management dashboard"""
    from whatsapp_manager import get_whatsapp_bot_status, get_whatsapp_bot_logs
    
    bot_status = get_whatsapp_bot_status()
    logs = get_whatsapp_bot_logs(100)
    
    return render_template('admin/whatsapp_bot.html',
                         bot_status=bot_status,
                         logs=logs)

@admin_bp.route('/whatsapp_bot/start', methods=['POST'])
@login_required
@admin_required
def start_bot():
    """Start WhatsApp bot"""
    try:
        from whatsapp_manager import start_whatsapp_bot
        result = start_whatsapp_bot()
        if result['status'] == 'started':
            flash('Bot do WhatsApp iniciado com sucesso!', 'success')
        elif result['status'] == 'already_running':
            flash('Bot do WhatsApp já está em execução.', 'info')
        else:
            flash(f'Erro ao iniciar bot: {result["message"]}', 'danger')
    except Exception as e:
        flash(f'Erro ao iniciar bot do WhatsApp: {str(e)}', 'danger')
    
    return redirect(url_for('admin.whatsapp_bot'))

@admin_bp.route('/whatsapp_bot/stop', methods=['POST'])
@login_required
@admin_required
def stop_bot():
    """Stop WhatsApp bot"""
    try:
        from whatsapp_manager import stop_whatsapp_bot
        result = stop_whatsapp_bot()
        if result['status'] == 'stopped':
            flash('Bot do WhatsApp parado com sucesso!', 'success')
        elif result['status'] == 'not_running':
            flash('Bot do WhatsApp não estava em execução.', 'info')
        else:
            flash(f'Erro ao parar bot: {result["message"]}', 'danger')
    except Exception as e:
        flash(f'Erro ao parar bot do WhatsApp: {str(e)}', 'danger')
    
    return redirect(url_for('admin.whatsapp_bot'))

@admin_bp.route('/whatsapp_bot/restart', methods=['POST'])
@login_required
@admin_required
def restart_bot():
    """Restart WhatsApp bot"""
    try:
        from whatsapp_manager import restart_whatsapp_bot
        result = restart_whatsapp_bot()
        flash('Bot do WhatsApp reiniciado com sucesso!', 'success')
    except Exception as e:
        flash(f'Erro ao reiniciar bot do WhatsApp: {str(e)}', 'danger')
    
    return redirect(url_for('admin.whatsapp_bot'))

@admin_bp.route('/whatsapp_bot/status')
@login_required
@admin_required
def bot_status_api():
    """Get bot status via API"""
    try:
        from whatsapp_manager import get_whatsapp_bot_status
        status = get_whatsapp_bot_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@admin_bp.route('/whatsapp_bot/logs')
@login_required
@admin_required
def bot_logs_api():
    """Get bot logs via API"""
    try:
        from whatsapp_manager import get_whatsapp_bot_logs
        lines = request.args.get('lines', 50, type=int)
        logs = get_whatsapp_bot_logs(lines)
        return jsonify({
            'status': 'success',
            'logs': logs
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@admin_bp.route('/whatsapp_bot/qr_code')
@login_required
@admin_required
def get_qr_code():
    """Get QR code data for WhatsApp connection"""
    try:
        import os
        qr_image_file = 'qr_code_image.txt'
        qr_data_file = 'qr_code.txt'
        
        # Check for QR code image first
        if os.path.exists(qr_image_file):
            with open(qr_image_file, 'r') as f:
                qr_image_data = f.read().strip()
            return jsonify({
                'status': 'success',
                'qr_image': qr_image_data,
                'has_image': True
            })
        # Fall back to raw QR data
        elif os.path.exists(qr_data_file):
            with open(qr_data_file, 'r') as f:
                qr_data = f.read().strip()
            return jsonify({
                'status': 'success',
                'qr_data': qr_data,
                'has_image': False
            })
        else:
            return jsonify({
                'status': 'not_found',
                'message': 'QR code not available. Start the bot first.'
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@admin_bp.route('/online_orders')
@login_required
@admin_required
def online_orders():
    """View and manage online orders"""
    db = get_db()
    from models import OnlineOrder
    
    status_filter = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    query = OnlineOrder.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    orders = query.order_by(OnlineOrder.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    pending_count = OnlineOrder.query.filter_by(status='pending').count()
    
    return render_template('admin/online_orders.html',
                         orders=orders,
                         status_filter=status_filter,
                         pending_count=pending_count)


@admin_bp.route('/online_orders/<int:order_id>/update_status', methods=['POST'])
@login_required
@admin_required
def update_order_status(order_id):
    """Update online order status"""
    try:
        db = get_db()
        from models import OnlineOrder
        
        order = OnlineOrder.query.get(order_id)
        if not order:
            flash('Pedido não encontrado.', 'danger')
            return redirect(url_for('admin.online_orders'))
        
        new_status = request.form.get('status')
        valid_statuses = ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'cancelled']
        
        if new_status not in valid_statuses:
            flash('Status inválido.', 'danger')
            return redirect(url_for('admin.online_orders'))
        
        order.status = new_status
        db.session.commit()
        
        flash(f'Status do pedido {order.order_number} atualizado para {new_status}.', 'success')
        return redirect(url_for('admin.online_orders'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar status: {str(e)}', 'danger')
        return redirect(url_for('admin.online_orders'))


@admin_bp.route('/api/pending_orders_count')
@login_required
def get_pending_orders_count():
    """API endpoint to get count of pending online orders"""
    try:
        from models import OnlineOrder
        pending_count = OnlineOrder.query.filter_by(status='pending').count()
        return jsonify({
            'success': True,
            'count': pending_count
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500