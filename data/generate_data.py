"""
generate_data.py
-----------------
Builds the product catalog CSV (products.csv) used by the whole app.
Every product gets:
  - its own generated image (via generate_images.py)
  - a starting stock level (drives live/dynamic pricing + inventory)
  - MRP / selling price / discount
  - a bulk-discount tier id (used on top of the normal discount)

Run:  python data/generate_data.py
(also auto-invoked by app.py on first run if products.csv is missing)
"""

import os
import random
import pandas as pd

from generate_images import generate_product_image

random.seed(42)

DATA_DIR = os.path.dirname(__file__)
CSV_PATH = os.path.join(DATA_DIR, "products.csv")

CATALOG = {
    "Smartphones": {
        "brands": ["Samsung", "Apple", "OnePlus", "Xiaomi", "Realme", "Vivo", "Samsung"],
        "models": ["Galaxy S24", "iPhone 15", "Nord 4", "Redmi Note 13", "Narzo 70", "V30", "Galaxy S25 Ultra"],
        "price_range": (12999, 149999),
    },
    "Laptops": {
        "brands": ["Dell", "HP", "Lenovo", "Asus", "Acer", "Apple"],
        "models": ["Inspiron 15", "Pavilion 14", "IdeaPad Slim 5", "Vivobook 16", "Aspire 7", "MacBook Air"],
        "price_range": (32999, 189999),
    },
    "Smart TVs": {
        "brands": ["Samsung", "LG", "Sony", "Mi", "TCL", "OnePlus"],
        "models": ["Crystal 4K 43\"", "UHD 55\"", "Bravia 50\"", "X Pro 43\"", "C-Series 55\"", "Y1S 43\""],
        "price_range": (14999, 129999),
    },
    "Tablets": {
        "brands": ["Apple", "Samsung", "Lenovo", "Xiaomi", "Realme"],
        "models": ["iPad 10th Gen", "Galaxy Tab S9", "Tab M10", "Pad 6", "Pad 2"],
        "price_range": (9999, 89999),
    },
    "Smart Watches": {
        "brands": ["Apple", "Samsung", "Noise", "boAt", "Fire-Boltt"],
        "models": ["Watch SE", "Galaxy Watch 6", "ColorFit Pro 4", "Wave Pro", "Phoenix"],
        "price_range": (1499, 42999),
    },
    "Gaming Consoles": {
        "brands": ["Sony", "Microsoft", "Nintendo"],
        "models": ["PlayStation 5", "Xbox Series X", "Switch OLED"],
        "price_range": (29999, 54999),
    },
    "Headphones": {
        "brands": ["boAt", "JBL", "Sony", "Sennheiser", "Noise"],
        "models": ["Rockerz 550", "Tune 720BT", "WH-CH520", "HD 250BT", "Buds VS104"],
        "price_range": (799, 24999),
    },
    "Speakers": {
        "brands": ["JBL", "boAt", "Sony", "Marshall"],
        "models": ["Flip 6", "Stone 1200", "SRS-XB13", "Emberton II"],
        "price_range": (1299, 19999),
    },
    "Cameras": {
        "brands": ["Canon", "Nikon", "Sony", "GoPro"],
        "models": ["EOS 1500D", "D3500", "Alpha ZV-E10", "Hero 12 Black"],
        "price_range": (14999, 129999),
    },
    "Printers": {
        "brands": ["HP", "Canon", "Epson"],
        "models": ["DeskJet 2331", "Pixma E477", "EcoTank L3250"],
        "price_range": (3499, 24999),
    },
    "Monitors": {
        "brands": ["Samsung", "LG", "Dell", "Acer"],
        "models": ["24\" FHD", "27\" QHD", "S2421H", "Nitro 27\""],
        "price_range": (6999, 42999),
    },
    "Keyboards": {
        "brands": ["Logitech", "boAt", "HP", "Dell"],
        "models": ["K120", "Airtype 1", "K200", "KB216"],
        "price_range": (599, 8999),
    },
    "Mouse": {
        "brands": ["Logitech", "HP", "Dell", "Zebronics"],
        "models": ["M235", "M100", "MS116", "Zeb-Comet"],
        "price_range": (349, 4999),
    },
    "Routers": {
        "brands": ["TP-Link", "D-Link", "Netgear", "Mercusys"],
        "models": ["Archer C6", "DIR-841", "R6120", "MR70X"],
        "price_range": (999, 8999),
    },
    "SSD & Storage": {
        "brands": ["Samsung", "WD", "Seagate", "Crucial"],
        "models": ["970 EVO 1TB", "Blue 500GB SSD", "Barracuda 1TB HDD", "MX500 500GB"],
        "price_range": (1499, 12999),
    },
    "Power Banks": {
        "brands": ["Mi", "boAt", "Ambrane", "Realme"],
        "models": ["Power Bank 20000mAh", "EnergyPro 10000", "10000 PD", "70W PowerBank"],
        "price_range": (799, 3999),
    },
    "Smart Home": {
        "brands": ["Amazon", "Google", "Mi", "TP-Link"],
        "models": ["Echo Dot 5th Gen", "Nest Mini", "Smart Bulb", "Smart Plug"],
        "price_range": (499, 6999),
    },
}


def _stock_status(qty):
    if qty <= 0:
        return "Out of Stock"
    if qty <= 15:
        return "Low Stock"
    if qty <= 60:
        return "Medium Stock"
    return "High Stock"


def _dynamic_price(base_price, qty):
    """Inventory-driven pricing per master spec: high stock -> lower price,
    low stock -> raised price, out of stock -> disabled."""
    if qty <= 0:
        return base_price
    if qty <= 15:
        return round(base_price * 1.08, -1)
    if qty <= 60:
        return base_price
    return round(base_price * 0.94, -1)


def build_catalog(n_per_model=2):
    rows = []
    pid = 1000
    for category, cfg in CATALOG.items():
        for brand, model in zip(cfg["brands"] * ((len(cfg["models"]) // len(cfg["brands"])) + 1), cfg["models"]):
            for variant in range(n_per_model):
                pid += 1
                lo, hi = cfg["price_range"]
                mrp = random.randint(lo, hi)
                mrp = round(mrp, -2)
                discount_pct = random.choice([5, 8, 10, 12, 15, 18, 20, 25, 30])
                base_selling = round(mrp * (1 - discount_pct / 100), -1)
                stock_qty = random.choice([0, 3, 8, 12, 25, 40, 70, 120, 200, 5])
                variant_label = f"{model}" + (f" ({['128GB','256GB','512GB','8GB RAM','Special Edition'][variant % 5]})" if variant else "")
                name = f"{brand} {variant_label}"
                rating = round(random.uniform(3.4, 4.9), 1)
                reviews = random.randint(20, 8000)
                warranty = random.choice(["6 Months", "1 Year", "2 Years"])
                seller = random.choice(["RetailTech Direct", "ElectroMart Hub", "PrimeGadget Sellers", "TechBazaar Store"])

                filename = f"p{pid}.jpg"
                generate_product_image(pid, category, brand, name, filename)

                rows.append({
                    "product_id": pid,
                    "category": category,
                    "brand": brand,
                    "name": name,
                    "mrp": mrp,
                    "base_price": base_selling,
                    "discount_pct": discount_pct,
                    "stock_qty": stock_qty,
                    "stock_status": _stock_status(stock_qty),
                    "current_price": _dynamic_price(base_selling, stock_qty),
                    "rating": rating,
                    "reviews": reviews,
                    "warranty": warranty,
                    "seller": seller,
                    "image": f"assets/images/{filename}",
                    "sold_total": random.randint(10, 5000),
                    "sold_today": random.randint(0, 40),
                })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = build_catalog(n_per_model=2)
    df.to_csv(CSV_PATH, index=False)
    print(f"Generated {len(df)} products -> {CSV_PATH}")
