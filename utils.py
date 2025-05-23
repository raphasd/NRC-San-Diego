from sqlalchemy import func
from datetime import datetime, timedelta
from models import InventoryItem, WasteLog

def get_low_stock_items():
    """Returns inventory items that are below their par level."""
    return InventoryItem.query.filter(InventoryItem.quantity < InventoryItem.par_level).all()

def calculate_total_inventory_value():
    """Calculates the total value of all inventory items."""
    items = InventoryItem.query.all()
    return sum(item.quantity * item.cost_per_unit for item in items)

def calculate_waste_stats():
    """Calculates waste statistics for the dashboard."""
    # Get current date and date 30 days ago
    today = datetime.now()
    thirty_days_ago = today - timedelta(days=30)
    
    # Get all waste logs from the last 30 days
    waste_logs = WasteLog.query.filter(WasteLog.created_at >= thirty_days_ago).all()
    
    # Calculate total waste cost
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
    
    # Sort dictionaries by value (descending)
    waste_by_reason = dict(sorted(waste_by_reason.items(), key=lambda x: x[1], reverse=True))
    waste_by_item = dict(sorted(waste_by_item.items(), key=lambda x: x[1], reverse=True))
    
    return {
        'total_waste_cost': total_waste_cost,
        'waste_by_reason': waste_by_reason,
        'waste_by_item': waste_by_item
    }

def format_currency(value):
    """Formats a number as currency."""
    return f"${value:.2f}"
