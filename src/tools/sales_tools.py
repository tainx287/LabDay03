# CellphoneS Sales Tools for ReAct Agent - Version 2 (Improved)

import json
import re
from src.tools.cellphones_db import PHONES_DB, DISCOUNTS_DB

def fuzzy_find_phone(query: str):
    q = query.strip().lower()
    
    # 1. Direct exact match check
    if q in PHONES_DB:
        return PHONES_DB[q]
        
    # 2. Extract numbers to prevent mismatched product generations (e.g. 15, 16, 17, 18, 24, 25)
    query_numbers = re.findall(r'\d+', q)
    
    # 3. Smart check based on brand words and exact generation number matching
    for key, val in PHONES_DB.items():
        key_numbers = re.findall(r'\d+', key)
        
        # If the user specified a number (generation/model number), it MUST match exactly
        if query_numbers:
            if not any(num in key_numbers for num in query_numbers):
                continue
        else:
            # If the user didn't specify a number, but the database key has a number,
            # we should avoid returning it as a generic match if the user is asking about general terms,
            # unless there's no other way.
            pass
            
        # Extract alphabetic words of length > 2
        words = [w for w in re.findall(r'[a-z]+', q) if len(w) > 2]
        if words and all(w in key for w in words):
            return val
            
    # 4. Final fallback containing check, with generation number protection
    for key, val in PHONES_DB.items():
        if key in q or q in key:
            key_numbers = re.findall(r'\d+', key)
            if query_numbers and not any(num in key_numbers for num in query_numbers):
                continue
            return val
            
    return None

def check_phone_specs(phone_name: str) -> str:
    """
    Checks specifications, price, color variants, stock levels, and retrieves the product image URL.
    Argument format: check_phone_specs(phone_name: str)
    """
    phone = fuzzy_find_phone(phone_name)
    if not phone:
        return json.dumps({
            "status": "error",
            "error_type": "not_found",
            "message": f"Điện thoại '{phone_name}' không tìm thấy ở CellphoneS. Hiện tại dòng máy này không có trong kho hàng hoặc không có thật."
        }, ensure_ascii=False)
        
    return json.dumps({
        "status": "success",
        "name": phone["name"],
        "price": f"{phone['price']:,}đ",
        "original_price": f"{phone['original_price']:,}đ",
        "stock": f"{phone['stock']} máy sẵn hàng",
        "colors": ", ".join(phone["colors"]),
        "specs": phone["specs"],
        "image_url": phone["image_url"]
    }, ensure_ascii=False)

def compare_phones(phone_1: str, phone_2: str) -> str:
    """
    Compares technical specifications and prices between two smartphones.
    Argument format: compare_phones(phone_1: str, phone_2: str)
    """
    p1 = fuzzy_find_phone(phone_1)
    p2 = fuzzy_find_phone(phone_2)
    
    if not p1 or not p2:
        missing = []
        if not p1: missing.append(phone_1)
        if not p2: missing.append(phone_2)
        return json.dumps({
            "status": "error",
            "error_type": "not_found",
            "message": f"Không thể so sánh. Không tìm thấy thiết bị: {', '.join(missing)} tại CellphoneS."
        }, ensure_ascii=False)
        
    return json.dumps({
        "status": "success",
        "phone_1": {
            "name": p1["name"],
            "price": f"{p1['price']:,}đ",
            "specs": p1["specs"],
            "image_url": p1["image_url"]
        },
        "phone_2": {
            "name": p2["name"],
            "price": f"{p2['price']:,}đ",
            "specs": p2["specs"],
            "image_url": p2["image_url"]
        }
    }, ensure_ascii=False)

def check_discount(brand: str) -> str:
    """
    Checks the latest discount codes, coupons, and promotional campaigns for a phone brand (e.g. apple, samsung, xiaomi, oppo, vivo, realme).
    Argument format: check_discount(brand: str)
    """
    b = brand.strip().lower()
    if "iphone" in b or "apple" in b:
        b = "apple"
    elif "samsung" in b or "galaxy" in b:
        b = "samsung"
    elif "xiaomi" in b or "redmi" in b:
        b = "xiaomi"
    elif "oppo" in b or "reno" in b:
        b = "oppo"
    elif "vivo" in b:
        b = "vivo"
    elif "realme" in b:
        b = "realme"
        
    discount = DISCOUNTS_DB.get(b)
    if not discount:
        return json.dumps({
            "status": "error",
            "message": f"Hiện tại hãng '{brand}' chưa có chương trình khuyến mãi riêng biệt. Các ưu đãi chung vẫn áp dụng."
        }, ensure_ascii=False)
        
    return json.dumps({
        "status": "success",
        "brand": b.capitalize(),
        "discount_info": discount
    }, ensure_ascii=False)

def search_phones(brand: str = None, min_price: int = None, max_price: int = None) -> str:
    """
    Tìm kiếm và lọc các điện thoại tại CellphoneS theo hãng (brand) và/hoặc khoảng giá (min_price đến max_price).
    Định dạng đối số: search_phones(brand: str = None, min_price: int = None, max_price: int = None)
    Ví dụ:
    - Tìm máy dưới 5 triệu: search_phones(max_price=5000000)
    - Tìm máy từ 10 đến 15 triệu: search_phones(min_price=10000000, max_price=15000000)
    - Tìm máy Samsung dưới 10 triệu: search_phones(brand='samsung', max_price=10000000)
    """
    results = []
    
    b = brand.strip().lower() if brand else None
    if b:
        if "apple" in b or "iphone" in b:
            b = "apple"
        elif "samsung" in b or "galaxy" in b:
            b = "samsung"
        elif "xiaomi" in b or "redmi" in b:
            b = "xiaomi"
        elif "oppo" in b or "reno" in b:
            b = "oppo"
        elif "vivo" in b:
            b = "vivo"
        elif "realme" in b:
            b = "realme"
            
    try:
        min_p = int(min_price) if min_price is not None else None
    except Exception:
        min_p = None
        
    try:
        max_p = int(max_price) if max_price is not None else None
    except Exception:
        max_p = None
    
    for key, phone in PHONES_DB.items():
        if b and phone["brand"] != b:
            continue
            
        price = phone["price"]
        if min_p is not None and price < min_p:
            continue
        if max_p is not None and price > max_p:
            continue
            
        results.append({
            "name": phone["name"],
            "price": f"{phone['price']:,}đ",
            "stock": f"{phone['stock']} máy sẵn hàng",
            "colors": ", ".join(phone["colors"]),
            "specs": phone["specs"]
        })
        
    if not results:
        filters = []
        if b: filters.append(f"hãng '{brand}'")
        if min_p is not None: filters.append(f"giá từ {min_p:,}đ")
        if max_p is not None: filters.append(f"giá dưới {max_p:,}đ")
        return json.dumps({
            "status": "error",
            "message": f"Không tìm thấy mẫu điện thoại nào phù hợp với bộ lọc ({' và '.join(filters)}) tại CellphoneS."
        }, ensure_ascii=False)
        
    # Return top 8 matches to avoid token limits
    return json.dumps({
        "status": "success",
        "count": len(results),
        "phones": results[:8]
    }, ensure_ascii=False)

# Exported tools list for ReActAgent
sales_tools_list = [
    {
        "name": "check_phone_specs",
        "description": "Tra cứu thông số kỹ thuật, giá bán, màu sắc và tồn kho của một mẫu điện thoại cụ thể từ CellphoneS. Định dạng: check_phone_specs(phone_name: str)",
        "func": check_phone_specs,
        "args_format": "phone_name (string)"
    },
    {
        "name": "compare_phones",
        "description": "So sánh thông số kỹ thuật và giá bán giữa 2 dòng điện thoại khác nhau. Định dạng: compare_phones(phone_1: str, phone_2: str)",
        "func": compare_phones,
        "args_format": "phone_1 (string), phone_2 (string)"
    },
    {
        "name": "check_discount",
        "description": "Kiểm tra các chương trình khuyến mãi, ưu đãi đặc quyền cho từng hãng điện thoại (apple, samsung, xiaomi, oppo, vivo, realme). Định dạng: check_discount(brand: str)",
        "func": check_discount,
        "args_format": "brand (string)"
    },
    {
        "name": "search_phones",
        "description": "Tìm kiếm và liệt kê danh sách các điện thoại theo hãng sản xuất (brand) hoặc khoảng giá bán (min_price: int, max_price: int). Hữu ích khi khách hỏi máy có giá dưới X triệu hoặc trong khoảng từ Y đến Z triệu. Định dạng: search_phones(brand: str = None, min_price: int = None, max_price: int = None)",
        "func": search_phones,
        "args_format": "brand (string), min_price (integer), max_price (integer)"
    }
]
