from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

# User model for authentication
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Define relationships
    inventory_items = db.relationship('InventoryItem', backref='creator', lazy=True)
    recipes = db.relationship('Recipe', backref='creator', lazy=True)
    waste_logs = db.relationship('WasteLog', backref='creator', lazy=True)
    sales = db.relationship('Sale', backref='creator', lazy=True)
    expenses = db.relationship('Expense', backref='creator', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

# Inventory category model
class InventoryCategory(db.Model):
    __tablename__ = 'inventory_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)
    description = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Define relationships
    inventory_items = db.relationship('InventoryItem', backref='category', lazy=True)
    
    def __repr__(self):
        return f'<InventoryCategory {self.name}>'

# Inventory item model
class InventoryItem(db.Model):
    __tablename__ = 'inventory_items'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.String(256))
    category_id = db.Column(db.Integer, db.ForeignKey('inventory_categories.id'), nullable=False)
    unit = db.Column(db.String(32), nullable=False)  # e.g., kg, liter, piece, etc.
    quantity = db.Column(db.Float, default=0.0)
    par_level = db.Column(db.Float, default=0.0)  # Minimum stock level
    cost_per_unit = db.Column(db.Float, default=0.0)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Define relationships
    recipe_items = db.relationship('RecipeItem', backref='inventory_item', lazy=True)
    waste_logs = db.relationship('WasteLog', backref='inventory_item', lazy=True)
    
    def is_below_par(self):
        return self.quantity < self.par_level
    
    def __repr__(self):
        return f'<InventoryItem {self.name}>'

# Recipe model
class Recipe(db.Model):
    __tablename__ = 'recipes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)
    description = db.Column(db.String(256))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Define relationships
    recipe_items = db.relationship('RecipeItem', backref='recipe', lazy=True, cascade='all, delete-orphan')
    
    @property
    def total_cost(self):
        return sum(item.cost for item in self.recipe_items)
    
    def __repr__(self):
        return f'<Recipe {self.name}>'

# Recipe item model (maps inventory items to recipes)
class RecipeItem(db.Model):
    __tablename__ = 'recipe_items'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    inventory_item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    @property
    def cost(self):
        return self.quantity * self.inventory_item.cost_per_unit
    
    def __repr__(self):
        return f'<RecipeItem {self.id}>'

# Waste log model
class WasteLog(db.Model):
    __tablename__ = 'waste_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    inventory_item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(256), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    @property
    def cost(self):
        return self.quantity * self.inventory_item.cost_per_unit
    
    def __repr__(self):
        return f'<WasteLog {self.id}>'

# Sales model
class Sale(db.Model):
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(256))
    category = db.Column(db.String(64), nullable=False)  # e.g., Dine-in, Takeout, Delivery
    payment_method = db.Column(db.String(32), nullable=False, default='Dinheiro')  # Payment method
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=True)  # Optional client
    delivery_region_id = db.Column(db.Integer, db.ForeignKey('delivery_regions.id'), nullable=True)  # Delivery region for delivery orders
    delivery_fee = db.Column(db.Float, default=0.0)  # Cached delivery fee amount
    discount = db.Column(db.Float, default=0.0)  # Discount amount in R$
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    sale_items = db.relationship('SaleItem', backref='sale', lazy=True, cascade='all, delete-orphan')
    delivery_region = db.relationship('DeliveryRegion', foreign_keys=[delivery_region_id], lazy=True)
    
    def __repr__(self):
        return f'<Sale {self.id}>'

# Expense model
class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(256))
    category = db.Column(db.String(64), nullable=False)  # e.g., Ingredients, Utilities, Rent
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<Expense {self.id}>'

# Client model
class Client(db.Model):
    __tablename__ = 'clients'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(128), nullable=False)
    birth_date = db.Column(db.Date, nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(256), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    sales = db.relationship('Sale', backref='client', lazy=True)
    
    def __repr__(self):
        return f'<Client {self.full_name}>'


class ProductCategory(db.Model):
    __tablename__ = 'product_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)
    description = db.Column(db.String(256))
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    products = db.relationship('Product', backref='product_category', lazy=True)
    
    def __repr__(self):
        return f'<ProductCategory {self.name}>'


class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('product_categories.id'), nullable=True)
    image_url = db.Column(db.String(512), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<Product {self.name}>'


class DeliveryRegion(db.Model):
    __tablename__ = 'delivery_regions'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False, unique=True)
    fee = db.Column(db.Float, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships will be defined in Sale model
    
    def __repr__(self):
        return f'<DeliveryRegion {self.name}: R$ {self.fee}>'


class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    product = db.relationship('Product', backref='sale_items', lazy=True)
    
    def __repr__(self):
        return f'<SaleItem {self.product.name} x{self.quantity}>'


class OnlineOrder(db.Model):
    __tablename__ = 'online_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(30), unique=True, nullable=False)
    customer_name = db.Column(db.String(128), nullable=False)
    customer_phone = db.Column(db.String(50), nullable=False)
    customer_email = db.Column(db.String(120), nullable=True)
    customer_address = db.Column(db.String(256), nullable=False)
    delivery_region_id = db.Column(db.Integer, db.ForeignKey('delivery_regions.id'), nullable=True)
    payment_method = db.Column(db.String(32), nullable=False, default='Dinheiro')
    subtotal = db.Column(db.Float, nullable=False)
    delivery_fee = db.Column(db.Float, default=0.0)
    discount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, confirmed, preparing, ready, delivered, cancelled
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=True)  # Link to created Sale
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=True)  # Link to created/existing Client
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    delivery_region = db.relationship('DeliveryRegion', lazy=True)
    sale = db.relationship('Sale', foreign_keys=[sale_id], lazy=True)
    client = db.relationship('Client', foreign_keys=[client_id], lazy=True)
    order_items = db.relationship('OnlineOrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<OnlineOrder {self.order_number}>'


class OnlineOrderItem(db.Model):
    __tablename__ = 'online_order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('online_orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    product = db.relationship('Product', lazy=True)
    
    def __repr__(self):
        return f'<OnlineOrderItem {self.product.name if self.product else "Unknown"} x{self.quantity}>'
