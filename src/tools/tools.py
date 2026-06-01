# Custom tools for the ReAct Agent

def check_stock(item_name: str) -> str:
    """
    Checks the available stock and price for a specific item.
    """
    stock_db = {
        "iphone": {"stock": 10, "price": 999.00},
        "macbook": {"stock": 5, "price": 1999.00},
        "ipad": {"stock": 0, "price": 499.00},
        "watch": {"stock": 15, "price": 299.00}
    }
    item_lower = item_name.strip().lower()
    for key, val in stock_db.items():
        if key in item_lower:
            return f"Stock for {key.capitalize()}: {val['stock']} units available. Price per unit: ${val['price']:.2f}."
    return f"Item '{item_name}' not found in stock."

def get_discount(coupon_code: str) -> str:
    """
    Returns the discount rate (as float) for a valid coupon code.
    """
    coupons = {
        "winner": 0.10,
        "superdeal": 0.20,
        "welcome": 0.05
    }
    code_lower = coupon_code.strip().lower()
    if code_lower in coupons:
        return f"Discount code '{coupon_code.upper()}' applied: {coupons[code_lower] * 100}% off."
    return "Invalid discount code."

def calc_shipping(weight: float, destination: str) -> str:
    """
    Calculates the shipping cost based on weight (kg) and destination.
    """
    dest_lower = destination.strip().lower()
    base_rate = 5.0
    
    if "hanoi" in dest_lower:
        cost = base_rate + (weight * 2.0)
    elif "hcm" in dest_lower or "ho chi minh" in dest_lower:
        cost = base_rate + (weight * 3.5)
    else:
        cost = base_rate + (weight * 5.0)
        
    return f"Shipping cost to {destination.strip()} for {weight}kg is ${cost:.2f}."

def calc_tax(amount: float, country_code: str) -> str:
    """
    Calculates the tax/VAT based on the purchase amount and 2-letter country code.
    """
    tax_rates = {
        "vn": 0.10, # 10% VAT in Vietnam
        "us": 0.08, # 8% in USA
        "sg": 0.07, # 7% in Singapore
        "uk": 0.20  # 20% VAT in UK
    }
    code_lower = country_code.strip().lower()
    if code_lower in tax_rates:
        rate = tax_rates[code_lower]
        tax_amount = amount * rate
        return f"Tax for {amount} in {country_code.upper()} is ${tax_amount:.2f} ({rate*100}% rate)."
    return f"Country code '{country_code}' not supported for tax calculation. Defaulting to 10% tax: ${amount * 0.10:.2f}."

# Exported tools list in the structure expected by ReActAgent
tools_list = [
    {
        "name": "check_stock",
        "description": "Checks the stock quantity and price for an item. Argument format: check_stock(item_name: str)",
        "func": check_stock,
        "args_format": "item_name (string)"
    },
    {
        "name": "get_discount",
        "description": "Checks the discount percentage for a coupon code. Argument format: get_discount(coupon_code: str)",
        "func": get_discount,
        "args_format": "coupon_code (string)"
    },
    {
        "name": "calc_shipping",
        "description": "Calculates shipping cost based on weight (kg) and destination city. Argument format: calc_shipping(weight: float, destination: str)",
        "func": calc_shipping,
        "args_format": "weight (float), destination (string)"
    },
    {
        "name": "calc_tax",
        "description": "Calculates tax/VAT based on the amount and 2-letter country code. Argument format: calc_tax(amount: float, country_code: str)",
        "func": calc_tax,
        "args_format": "amount (float), country_code (string)"
    }
]
