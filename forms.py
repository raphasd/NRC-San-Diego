from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField, FloatField, DateField, IntegerField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Optional, NumberRange
from wtforms.widgets import HiddenInput

from models import User, InventoryCategory, InventoryItem, Recipe

# Authentication Forms
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=20)])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is taken. Please choose a different one.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is taken. Please choose a different one.')

# Inventory Forms
class InventoryCategoryForm(FlaskForm):
    name = StringField('Category Name', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=256)])
    submit = SubmitField('Save Category')
    
    def validate_name(self, name):
        category = InventoryCategory.query.filter_by(name=name.data).first()
        if category and (not hasattr(self, 'id') or category.id != self.id.data):
            raise ValidationError('That category name already exists. Please choose a different one.')

class InventoryItemForm(FlaskForm):
    name = StringField('Item Name', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=256)])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    unit = StringField('Unit of Measurement', validators=[DataRequired(), Length(max=32)])
    quantity = FloatField('Current Quantity', validators=[DataRequired(), NumberRange(min=0)])
    par_level = FloatField('Par Level', validators=[DataRequired(), NumberRange(min=0)])
    cost_per_unit = FloatField('Cost Per Unit', validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField('Save Item')
    
    def __init__(self, *args, **kwargs):
        super(InventoryItemForm, self).__init__(*args, **kwargs)
        self.category_id.choices = [(c.id, c.name) for c in InventoryCategory.query.order_by('name').all()]

# Recipe Forms
class RecipeForm(FlaskForm):
    name = StringField('Recipe Name', validators=[DataRequired(), Length(max=64)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=256)])
    submit = SubmitField('Save Recipe')
    
    def validate_name(self, name):
        recipe = Recipe.query.filter_by(name=name.data).first()
        if recipe and (not hasattr(self, 'id') or recipe.id != self.id.data):
            raise ValidationError('That recipe name already exists. Please choose a different one.')

class RecipeItemForm(FlaskForm):
    recipe_id = IntegerField(widget=HiddenInput())
    inventory_item_id = SelectField('Ingredient', coerce=int, validators=[DataRequired()])
    quantity = FloatField('Quantity', validators=[DataRequired(), NumberRange(min=0.01)])
    submit = SubmitField('Add Ingredient')
    
    def __init__(self, *args, **kwargs):
        super(RecipeItemForm, self).__init__(*args, **kwargs)
        self.inventory_item_id.choices = [(i.id, f"{i.name} ({i.unit})") for i in InventoryItem.query.order_by('name').all()]

# Waste Forms
class WasteLogForm(FlaskForm):
    inventory_item_id = SelectField('Item', coerce=int, validators=[DataRequired()])
    quantity = FloatField('Quantity Wasted', validators=[DataRequired(), NumberRange(min=0.01)])
    reason = StringField('Reason for Waste', validators=[DataRequired(), Length(max=256)])
    submit = SubmitField('Log Waste')
    
    def __init__(self, *args, **kwargs):
        super(WasteLogForm, self).__init__(*args, **kwargs)
        self.inventory_item_id.choices = [(i.id, f"{i.name} ({i.unit})") for i in InventoryItem.query.order_by('name').all()]

# Financial Forms
class SaleForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    amount = FloatField('Amount', validators=[DataRequired(), NumberRange(min=0.01)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=256)])
    category = SelectField('Category', validators=[DataRequired()], choices=[
        ('Dine-in', 'Dine-in'),
        ('Takeout', 'Takeout'),
        ('Delivery', 'Delivery'),
        ('Catering', 'Catering'),
        ('Other', 'Other')
    ])
    submit = SubmitField('Record Sale')

class ExpenseForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    amount = FloatField('Amount', validators=[DataRequired(), NumberRange(min=0.01)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=256)])
    category = SelectField('Category', validators=[DataRequired()], choices=[
        ('Ingredients', 'Ingredients'),
        ('Utilities', 'Utilities'),
        ('Rent', 'Rent'),
        ('Wages', 'Wages'),
        ('Equipment', 'Equipment'),
        ('Marketing', 'Marketing'),
        ('Other', 'Other')
    ])
    submit = SubmitField('Record Expense')

# Report Forms
class DateRangeForm(FlaskForm):
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    submit = SubmitField('Generate Report')
