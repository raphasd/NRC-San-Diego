from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField, FloatField, DateField, IntegerField, HiddenField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Optional, NumberRange
from wtforms.widgets import HiddenInput

from models import User, InventoryCategory, InventoryItem, Recipe, ProductCategory

# Authentication Forms
class LoginForm(FlaskForm):
    username = StringField('Nome de Usuário', validators=[DataRequired(), Length(min=2, max=20)])
    password = PasswordField('Senha', validators=[DataRequired()])
    remember = BooleanField('Lembrar-me')
    submit = SubmitField('Entrar')

class RegisterForm(FlaskForm):
    username = StringField('Nome de Usuário', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Senha', validators=[DataRequired()])
    confirm_password = PasswordField('Confirmar Senha', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Cadastrar')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Este nome de usuário já está em uso. Por favor, escolha outro.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Este email já está em uso. Por favor, escolha outro.')

# Inventory Forms
class InventoryCategoryForm(FlaskForm):
    name = StringField('Nome da Categoria', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    submit = SubmitField('Salvar Categoria')
    
    def validate_name(self, name):
        category = InventoryCategory.query.filter_by(name=name.data).first()
        if category and (not hasattr(self, 'id') or category.id != self.id.data):
            raise ValidationError('Este nome de categoria já existe. Por favor, escolha outro.')

class InventoryItemForm(FlaskForm):
    name = StringField('Nome do Item', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    category_id = SelectField('Categoria', coerce=int, validators=[DataRequired()])
    unit = StringField('Unidade de Medida', validators=[DataRequired(), Length(max=32)])
    quantity = FloatField('Quantidade Atual', validators=[DataRequired(), NumberRange(min=0)])
    par_level = FloatField('Nível Mínimo', validators=[DataRequired(), NumberRange(min=0)])
    cost_per_unit = FloatField('Custo Por Unidade', validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField('Salvar Item')
    
    def __init__(self, *args, **kwargs):
        super(InventoryItemForm, self).__init__(*args, **kwargs)
        self.category_id.choices = [(c.id, c.name) for c in InventoryCategory.query.order_by('name').all()]
    
    def validate_quantity(self, quantity):
        """Validate quantity based on unit type"""
        unit = self.unit.data.lower().strip() if self.unit.data else ""
        whole_number_units = ['unidade', 'un', 'peça', 'peca', 'unid', 'und']
        
        if unit in whole_number_units:
            if quantity.data and quantity.data % 1 != 0:
                raise ValidationError('Para unidades como "unidade", apenas números inteiros são permitidos.')
    
    def validate_par_level(self, par_level):
        """Validate par level based on unit type"""
        unit = self.unit.data.lower().strip() if self.unit.data else ""
        whole_number_units = ['unidade', 'un', 'peça', 'peca', 'unid', 'und']
        
        if unit in whole_number_units:
            if par_level.data and par_level.data % 1 != 0:
                raise ValidationError('Para unidades como "unidade", apenas números inteiros são permitidos.')

# Recipe Forms
class RecipeForm(FlaskForm):
    name = StringField('Nome da Receita', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    submit = SubmitField('Salvar Receita')
    
    def validate_name(self, name):
        recipe = Recipe.query.filter_by(name=name.data).first()
        if recipe and (not hasattr(self, 'id') or recipe.id != self.id.data):
            raise ValidationError('Este nome de receita já existe. Por favor, escolha outro.')

class RecipeItemForm(FlaskForm):
    recipe_id = IntegerField(widget=HiddenInput())
    inventory_item_id = SelectField('Ingrediente', coerce=int, validators=[DataRequired()])
    quantity = FloatField('Quantidade', validators=[DataRequired(), NumberRange(min=0.01)])
    submit = SubmitField('Adicionar Ingrediente')
    
    def __init__(self, *args, **kwargs):
        super(RecipeItemForm, self).__init__(*args, **kwargs)
        self.inventory_item_id.choices = [(i.id, f"{i.name} ({i.unit})") for i in InventoryItem.query.order_by('name').all()]

# Waste Forms
class WasteLogForm(FlaskForm):
    inventory_item_id = SelectField('Item', coerce=int, validators=[DataRequired()])
    quantity = FloatField('Quantidade Desperdiçada', validators=[DataRequired(), NumberRange(min=0.01)])
    reason = StringField('Motivo do Desperdício', validators=[DataRequired(), Length(max=256)])
    submit = SubmitField('Registrar Desperdício')
    
    def __init__(self, *args, **kwargs):
        super(WasteLogForm, self).__init__(*args, **kwargs)
        self.inventory_item_id.choices = [(i.id, f"{i.name} ({i.unit})") for i in InventoryItem.query.order_by('name').all()]

# Client Forms
class ClientForm(FlaskForm):
    full_name = StringField('Nome Completo', validators=[DataRequired(), Length(max=128)])
    birth_date = StringField('Data de Nascimento', validators=[Optional()], render_kw={"placeholder": "DD/MM/AAAA (opcional)"})
    phone = StringField('Telefone', validators=[DataRequired(), Length(max=20)])
    address = TextAreaField('Endereço', validators=[DataRequired(), Length(max=256)])
    email = StringField('E-mail', validators=[Optional(), Email(), Length(max=120)])
    submit = SubmitField('Salvar Cliente')
    
    def validate_birth_date(self, birth_date):
        if birth_date.data and birth_date.data.strip():  # Only validate if data is provided
            from datetime import datetime
            try:
                # Tenta converter DD/MM/YYYY para objeto date
                date_obj = datetime.strptime(birth_date.data, '%d/%m/%Y').date()
                # Verifica se a data não é futura
                from datetime import date
                if date_obj > date.today():
                    raise ValidationError('A data de nascimento não pode ser futura.')
            except ValueError:
                raise ValidationError('Formato de data inválido. Use DD/MM/AAAA.')
    
    def validate_phone(self, phone):
        from models import Client
        client = Client.query.filter_by(phone=phone.data).first()
        if client and (not hasattr(self, 'client_id') or client.id != getattr(self, 'client_id', None)):
            raise ValidationError('Este telefone já está cadastrado para outro cliente.')

# Financial Forms
class SaleForm(FlaskForm):
    date = DateField('Data', validators=[DataRequired()])
    amount = FloatField('Valor Total', validators=[DataRequired(), NumberRange(min=0.01)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    category = SelectField('Categoria', validators=[DataRequired()], choices=[
        ('Dine-in', 'No Local'),
        ('Takeout', 'Para Viagem'),
        ('Delivery', 'Entrega'),
        ('Catering', 'Eventos'),
        ('Other', 'Outros')
    ])
    payment_method = SelectField('Forma de Pagamento', validators=[DataRequired()], choices=[
        ('Dinheiro', 'Dinheiro'),
        ('Cartão de Crédito', 'Cartão de Crédito'),
        ('Cartão de Débito', 'Cartão de Débito'),
        ('PIX', 'PIX')
    ], default='Dinheiro')
    client_search = StringField('Cliente', validators=[Optional()], render_kw={"placeholder": "Digite o nome do cliente..."})
    client_id = IntegerField(widget=HiddenInput())
    delivery_region_id = SelectField('Região de Entrega', coerce=int, validators=[Optional()])
    discount = FloatField('Desconto (R$)', validators=[Optional(), NumberRange(min=0)], default=0.0)
    submit = SubmitField('Registrar Venda')
    
    def __init__(self, *args, **kwargs):
        super(SaleForm, self).__init__(*args, **kwargs)
        from models import DeliveryRegion
        self.delivery_region_id.choices = [(0, 'Selecione uma região...')] + [(r.id, f"{r.name} - R$ {r.fee:.2f}") for r in DeliveryRegion.query.filter_by(is_active=True).order_by('name').all()]

class ExpenseForm(FlaskForm):
    date = DateField('Data', validators=[DataRequired()])
    amount = FloatField('Valor', validators=[DataRequired(), NumberRange(min=0.01)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    category = SelectField('Categoria', validators=[DataRequired()], choices=[
        ('Ingredients', 'Ingredientes'),
        ('Utilities', 'Utilidades'),
        ('Rent', 'Aluguel'),
        ('Wages', 'Salários'),
        ('Equipment', 'Equipamentos'),
        ('Marketing', 'Marketing'),
        ('Other', 'Outros')
    ])
    submit = SubmitField('Registrar Despesa')

# Product Category Forms
class ProductCategoryForm(FlaskForm):
    name = StringField('Nome da Categoria', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Descrição', validators=[Optional(), Length(max=256)])
    display_order = IntegerField('Ordem de Exibição', validators=[Optional()], default=0)
    submit = SubmitField('Salvar Categoria')
    
    def validate_name(self, name):
        category = ProductCategory.query.filter_by(name=name.data).first()
        if category and (not hasattr(self, 'category_id') or category.id != getattr(self, 'category_id', None)):
            raise ValidationError('Esta categoria já existe. Por favor, escolha outro nome.')

# Product Forms
class ProductForm(FlaskForm):
    name = StringField('Nome do Produto', validators=[DataRequired(), Length(max=128)])
    description = TextAreaField('Descrição do Produto')
    price = FloatField('Preço (R$)', validators=[DataRequired(), NumberRange(min=0.01)])
    category_id = SelectField('Categoria', coerce=int, validators=[DataRequired()])
    image_url = StringField('URL da Imagem', validators=[Length(max=512)])
    submit = SubmitField('Salvar Produto')
    
    def __init__(self, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.category_id.choices = [(c.id, c.name) for c in ProductCategory.query.filter_by(is_active=True).order_by(ProductCategory.display_order, ProductCategory.name).all()]
    
    def validate_name(self, name):
        from models import Product
        product = Product.query.filter_by(name=name.data, is_active=True).first()
        if product and (not hasattr(self, 'product_id') or product.id != getattr(self, 'product_id', None)):
            raise ValidationError('Já existe um produto com este nome.')

# Report Forms
class DateRangeForm(FlaskForm):
    start_date = DateField('Data Inicial', validators=[DataRequired()])
    end_date = DateField('Data Final', validators=[DataRequired()])
    submit = SubmitField('Gerar Relatório')
