"""
Setup script to create a test user for the Pizza Restaurant Management System
"""
from app import app, db
from models import User, InventoryCategory, InventoryItem
from werkzeug.security import generate_password_hash

def create_test_user():
    """Create a test user if one doesn't exist"""
    with app.app_context():
        # Check if any users exist
        if User.query.count() == 0:
            print("Creating test user...")
            user = User(
                username="admin",
                email="admin@pizza.com",
                is_admin=True,
                password_hash=generate_password_hash("password123")
            )
            db.session.add(user)
            db.session.commit()
            print(f"Test user created successfully! Username: admin, Password: password123")
        else:
            print("Users already exist in the database. No test user created.")

def create_sample_inventory():
    """Create sample inventory categories and items"""
    with app.app_context():
        # Check if any inventory categories exist
        if InventoryCategory.query.count() == 0:
            print("Creating sample inventory categories...")
            categories = [
                InventoryCategory(name="Dough & Bases", description="Pizza dough and bases"),
                InventoryCategory(name="Sauces", description="Pizza sauces and condiments"),
                InventoryCategory(name="Cheese", description="Different types of cheese"),
                InventoryCategory(name="Meat Toppings", description="Meat toppings for pizzas"),
                InventoryCategory(name="Vegetable Toppings", description="Vegetable toppings for pizzas"),
                InventoryCategory(name="Packaging", description="Boxes, bags, and other packaging items"),
                InventoryCategory(name="Beverages", description="Drinks and beverages"),
                InventoryCategory(name="Cleaning Supplies", description="Cleaning products and utensils"),
            ]
            db.session.add_all(categories)
            db.session.commit()
            print("Sample inventory categories created!")
            
            # Add sample inventory items after categories are created
            print("Creating sample inventory items...")
            user = User.query.first()
            if not user:
                print("No user found to associate with inventory items.")
                return
                
            dough_category = InventoryCategory.query.filter_by(name="Dough & Bases").first()
            sauce_category = InventoryCategory.query.filter_by(name="Sauces").first()
            cheese_category = InventoryCategory.query.filter_by(name="Cheese").first()
            meat_category = InventoryCategory.query.filter_by(name="Meat Toppings").first()
            veg_category = InventoryCategory.query.filter_by(name="Vegetable Toppings").first()
            
            items = [
                # Dough items
                InventoryItem(
                    name="Pizza Dough", 
                    description="Fresh pizza dough", 
                    category_id=dough_category.id, 
                    unit="kg", 
                    quantity=25.0, 
                    par_level=10.0, 
                    cost_per_unit=2.50, 
                    created_by=user.id
                ),
                InventoryItem(
                    name="Gluten-Free Dough", 
                    description="Gluten-free pizza base", 
                    category_id=dough_category.id, 
                    unit="kg", 
                    quantity=5.0, 
                    par_level=3.0, 
                    cost_per_unit=5.75, 
                    created_by=user.id
                ),
                
                # Sauce items
                InventoryItem(
                    name="Tomato Sauce", 
                    description="Classic pizza tomato sauce", 
                    category_id=sauce_category.id, 
                    unit="liter", 
                    quantity=15.0, 
                    par_level=5.0, 
                    cost_per_unit=3.25, 
                    created_by=user.id
                ),
                InventoryItem(
                    name="BBQ Sauce", 
                    description="Barbecue sauce for specialty pizzas", 
                    category_id=sauce_category.id, 
                    unit="liter", 
                    quantity=5.0, 
                    par_level=2.0, 
                    cost_per_unit=4.50, 
                    created_by=user.id
                ),
                
                # Cheese items
                InventoryItem(
                    name="Mozzarella", 
                    description="Shredded mozzarella cheese", 
                    category_id=cheese_category.id, 
                    unit="kg", 
                    quantity=20.0, 
                    par_level=8.0, 
                    cost_per_unit=7.25, 
                    created_by=user.id
                ),
                InventoryItem(
                    name="Parmesan", 
                    description="Grated parmesan cheese", 
                    category_id=cheese_category.id, 
                    unit="kg", 
                    quantity=3.0, 
                    par_level=1.5, 
                    cost_per_unit=12.00, 
                    created_by=user.id
                ),
                
                # Meat items
                InventoryItem(
                    name="Pepperoni", 
                    description="Sliced pepperoni", 
                    category_id=meat_category.id, 
                    unit="kg", 
                    quantity=8.0, 
                    par_level=3.0, 
                    cost_per_unit=9.50, 
                    created_by=user.id
                ),
                InventoryItem(
                    name="Ham", 
                    description="Diced ham", 
                    category_id=meat_category.id, 
                    unit="kg", 
                    quantity=6.0, 
                    par_level=2.0, 
                    cost_per_unit=8.25, 
                    created_by=user.id
                ),
                
                # Vegetable items
                InventoryItem(
                    name="Mushrooms", 
                    description="Sliced mushrooms", 
                    category_id=veg_category.id, 
                    unit="kg", 
                    quantity=4.0, 
                    par_level=2.0, 
                    cost_per_unit=5.75, 
                    created_by=user.id
                ),
                InventoryItem(
                    name="Bell Peppers", 
                    description="Sliced bell peppers", 
                    category_id=veg_category.id, 
                    unit="kg", 
                    quantity=3.5, 
                    par_level=1.5, 
                    cost_per_unit=4.25, 
                    created_by=user.id
                ),
            ]
            
            db.session.add_all(items)
            db.session.commit()
            print("Sample inventory items created!")
        else:
            print("Inventory categories already exist in the database. No sample data created.")

if __name__ == "__main__":
    create_test_user()
    create_sample_inventory()
    print("Setup complete!")