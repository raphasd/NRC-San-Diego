"""
Setup script to create delivery regions for the Pizza Restaurant Management System
"""
from app import app, db
from models import DeliveryRegion

def create_delivery_regions():
    """Create delivery regions with their fees"""
    with app.app_context():
        # Check if regions already exist
        if DeliveryRegion.query.first():
            print("Delivery regions already exist, skipping creation.")
            return
        
        regions = [
            ("Alpes das Aguas", 12.00),
            ("Dentro da cidade", 5.00),
            ("Loteamento Santana", 8.00),
            ("Terra Prometida", 10.00),
            ("Aguas", 15.00),
            ("Graminha", 20.00),
            ("Condominio Recanto das Aguas", 25.00),
            ("Thermas de Sao Pedro", 25.00),
            ("Floresta Escura", 15.00),
            ("Serra comeco", 15.00),
            ("Serra Verde", 20.00),
            ("Chacara ABC", 8.00),
            ("Chacaras Primavera", 20.00),
        ]
        
        for name, fee in regions:
            region = DeliveryRegion(name=name, fee=fee)
            db.session.add(region)
            print(f"Created delivery region: {name} - R$ {fee:.2f}")
        
        db.session.commit()
        print(f"Successfully created {len(regions)} delivery regions.")

if __name__ == "__main__":
    create_delivery_regions()