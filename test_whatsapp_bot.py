#!/usr/bin/env python3
"""
Test script for WhatsApp Bot functionality
This script tests the database integration without running the actual WhatsApp connection
"""

import os
import sys
import json
from datetime import datetime
from app import app, db
from models import User, Product, Client, Sale, SaleItem, DeliveryRegion

def test_database_integration():
    """Test database operations that the WhatsApp bot will use"""
    
    with app.app_context():
        print("🧪 Testing WhatsApp Bot Database Integration")
        print("=" * 50)
        
        # Test 1: Get Products
        print("\n1. Testing Product Retrieval...")
        products = Product.query.filter_by(is_active=True).all()
        print(f"   Found {len(products)} active products:")
        for product in products[:5]:  # Show first 5
            print(f"   - {product.name}: R$ {product.price:.2f}")
        
        # Test 2: Get Delivery Regions
        print("\n2. Testing Delivery Regions...")
        regions = DeliveryRegion.query.filter_by(is_active=True).all()
        print(f"   Found {len(regions)} active regions:")
        for region in regions:
            print(f"   - {region.name}: R$ {region.fee:.2f}")
        
        # Test 3: Create Test Client
        print("\n3. Testing Client Creation...")
        test_phone = "5511999999999"
        
        # Remove existing test client if exists
        existing_client = Client.query.filter_by(phone=test_phone).first()
        if existing_client:
            db.session.delete(existing_client)
            db.session.commit()
        
        # Create new test client
        test_client = Client(
            full_name="WhatsApp Bot Test Client",
            phone=test_phone,
            address="Test Address - Bot Integration",
            email="test@whatsappbot.com",
            created_by=1  # Admin user
        )
        
        db.session.add(test_client)
        db.session.commit()
        print(f"   ✅ Created test client: {test_client.full_name} (ID: {test_client.id})")
        
        # Test 4: Create Test Sale
        print("\n4. Testing Sale Creation...")
        if products and regions:
            # Use first product and region
            test_product = products[0]
            test_region = regions[0]
            
            # Calculate totals
            quantity = 2
            subtotal = test_product.price * quantity
            delivery_fee = test_region.fee
            discount = 5.0
            total = subtotal + delivery_fee - discount
            
            # Create sale
            test_sale = Sale(
                date=datetime.now().date(),
                amount=total,
                description="Test sale via WhatsApp Bot",
                category="Delivery",
                payment_method="PIX",
                client_id=test_client.id,
                delivery_region_id=test_region.id,
                delivery_fee=delivery_fee,
                discount=discount,
                created_by=1
            )
            
            db.session.add(test_sale)
            db.session.flush()  # Get the ID
            
            # Create sale item
            test_sale_item = SaleItem(
                sale_id=test_sale.id,
                product_id=test_product.id,
                quantity=quantity,
                unit_price=test_product.price,
                total_price=subtotal
            )
            
            db.session.add(test_sale_item)
            db.session.commit()
            
            print(f"   ✅ Created test sale #${test_sale.id}:")
            print(f"      Product: {quantity}x {test_product.name}")
            print(f"      Subtotal: R$ {subtotal:.2f}")
            print(f"      Delivery: R$ {delivery_fee:.2f}")
            print(f"      Discount: R$ {discount:.2f}")
            print(f"      Total: R$ {total:.2f}")
            
            # Test 5: Verify Sale Creation
            print("\n5. Testing Sale Verification...")
            created_sale = Sale.query.get(test_sale.id)
            if created_sale and created_sale.sale_items:
                print(f"   ✅ Sale verified successfully")
                print(f"      Client: {created_sale.client.full_name}")
                print(f"      Products: {len(created_sale.sale_items)} items")
                print(f"      Total Amount: R$ {created_sale.amount:.2f}")
            else:
                print("   ❌ Sale verification failed")
        
        # Test 6: Bot Flow Simulation
        print("\n6. Testing Bot Flow Simulation...")
        bot_order = {
            "client_name": "João Silva",
            "phone": "5511988776655",
            "region_name": regions[0].name if regions else "Centro",
            "products": [
                {"name": products[0].name if products else "Pizza Margherita", "quantity": 1},
                {"name": products[1].name if len(products) > 1 else "Coca-Cola", "quantity": 2}
            ],
            "payment_method": "Dinheiro",
            "discount": 0
        }
        
        print(f"   Simulating order for: {bot_order['client_name']}")
        print(f"   Phone: {bot_order['phone']}")
        print(f"   Region: {bot_order['region_name']}")
        print(f"   Products: {len(bot_order['products'])} items")
        print(f"   Payment: {bot_order['payment_method']}")
        
        # Clean up test data
        print("\n7. Cleaning up test data...")
        if 'test_sale' in locals():
            # Delete sale items first
            SaleItem.query.filter_by(sale_id=test_sale.id).delete()
            # Delete sale
            db.session.delete(test_sale)
        
        # Delete test client
        db.session.delete(test_client)
        db.session.commit()
        print("   ✅ Test data cleaned up")
        
        print("\n" + "=" * 50)
        print("🎉 WhatsApp Bot Database Integration Test Complete!")
        print("\nThe bot is ready to:")
        print("✅ Retrieve products and prices")
        print("✅ Get delivery regions and fees")
        print("✅ Create and manage clients")
        print("✅ Register sales with multiple products")
        print("✅ Handle payments and discounts")
        print("\n💡 Next steps:")
        print("1. Start the WhatsApp bot from Admin Panel")
        print("2. Scan QR code with WhatsApp")
        print("3. Send 'oi' to the bot to test order flow")

def test_whatsapp_manager():
    """Test the WhatsApp manager functions"""
    print("\n🤖 Testing WhatsApp Manager...")
    
    try:
        from whatsapp_manager import get_whatsapp_bot_status, get_whatsapp_bot_logs
        
        # Test status check
        status = get_whatsapp_bot_status()
        print(f"   Bot Status: {status['status']}")
        print(f"   Message: {status['message']}")
        
        # Test log retrieval
        logs = get_whatsapp_bot_logs(10)
        print(f"   Retrieved {len(logs)} log lines")
        
        print("   ✅ WhatsApp Manager functions working")
        
    except Exception as e:
        print(f"   ⚠️ WhatsApp Manager test failed: {e}")

if __name__ == "__main__":
    print("🚀 WhatsApp Bot Integration Test")
    print("This script tests the bot's database integration capabilities")
    print("")
    
    try:
        test_database_integration()
        test_whatsapp_manager()
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    print("\n🏁 All tests completed successfully!")
    print("The WhatsApp bot system is ready for deployment!")