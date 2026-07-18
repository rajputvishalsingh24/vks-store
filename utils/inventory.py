"""
inventory.py
------------
Live inventory manager. Product stock is loaded into Streamlit
session_state once per session and mutated in place whenever an order is
placed, so stock counts, stock-status badges, and dynamic pricing update
immediately/live across the whole app (product grid, product page,
cart, dashboards) without a page reload.
"""

import os
import re
import glob
import streamlit as st
import pandas as pd

REAL_PHOTOS_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "real_photos")


def _stock_status(qty: int) -> str:
    if qty <= 0:
        return "Out of Stock"
    if qty <= 15:
        return "Low Stock"
    if qty <= 60:
        return "Medium Stock"
    return "High Stock"


def _dynamic_price(base_price: float, qty: int) -> float:
    if qty <= 0:
        return base_price
    if qty <= 15:
        return round(base_price * 1.08, -1)
    if qty <= 60:
        return base_price
    return round(base_price * 0.94, -1)


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text


def _scan_real_photos() -> dict:
    """Scans assets/real_photos/ for image files and builds a lookup dict
    keyed by both product_id (e.g. '1001.jpg') and a slugified product
    name (e.g. 'samsung_galaxy_s24.jpg'), so real photos can be matched
    either by ID or by a human-readable filename."""
    lookup = {}
    if not os.path.isdir(REAL_PHOTOS_DIR):
        return lookup
    for filepath in glob.glob(os.path.join(REAL_PHOTOS_DIR, "*")):
        if not os.path.isfile(filepath):
            continue
        ext = os.path.splitext(filepath)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        stem = os.path.splitext(os.path.basename(filepath))[0]
        lookup[stem.lower()] = os.path.relpath(filepath, os.path.join(os.path.dirname(__file__), ".."))
    return lookup


def init_inventory(df: pd.DataFrame):
    """Load the product catalog into live session state exactly once.
    Any real photo found in assets/real_photos/ (named either by product
    ID like '1001.jpg' or by product name like 'samsung_galaxy_s24.jpg')
    automatically overrides the generated placeholder — no admin login
    or manual upload step needed."""
    if "inventory" not in st.session_state:
        st.session_state.inventory = df.set_index("product_id").to_dict(orient="index")
        real_photos = _scan_real_photos()
        for pid, row in st.session_state.inventory.items():
            row["generated_image"] = row["image"]  # keep original for revert
            match = real_photos.get(str(pid)) or real_photos.get(_slugify(row["name"]))
            if match:
                row["image"] = match
    if "sold_today_live" not in st.session_state:
        st.session_state.sold_today_live = {
            pid: row["sold_today"] for pid, row in st.session_state.inventory.items()
        }


def get_product(product_id: int) -> dict:
    return st.session_state.inventory[product_id]


def get_all_products_df() -> pd.DataFrame:
    df = pd.DataFrame.from_dict(st.session_state.inventory, orient="index")
    df.index.name = "product_id"
    df = df.reset_index()
    return df


def is_available(product_id: int, qty: int = 1) -> bool:
    return st.session_state.inventory[product_id]["stock_qty"] >= qty


def deduct_stock(product_id: int, qty: int):
    """Live stock deduction — reflected instantly across the whole app."""
    inv = st.session_state.inventory[product_id]
    inv["stock_qty"] = max(0, inv["stock_qty"] - qty)
    inv["stock_status"] = _stock_status(inv["stock_qty"])
    inv["current_price"] = _dynamic_price(inv["base_price"], inv["stock_qty"])
    inv["sold_total"] = inv.get("sold_total", 0) + qty
    st.session_state.sold_today_live[product_id] = (
        st.session_state.sold_today_live.get(product_id, 0) + qty
    )


def restock(product_id: int, qty: int):
    """Admin/inventory-management restock action — also live."""
    inv = st.session_state.inventory[product_id]
    inv["stock_qty"] = inv["stock_qty"] + qty
    inv["stock_status"] = _stock_status(inv["stock_qty"])
    inv["current_price"] = _dynamic_price(inv["base_price"], inv["stock_qty"])


def set_product_price(product_id: int, new_mrp: float = None, new_discount_pct: float = None):
    """Admin action: manually override a product's MRP and/or discount %.
    current_price is recalculated from these before dynamic (stock-based)
    pricing is re-applied."""
    inv = st.session_state.inventory[product_id]
    if new_mrp is not None:
        inv["mrp"] = new_mrp
    if new_discount_pct is not None:
        inv["discount_pct"] = new_discount_pct
    inv["base_price"] = round(inv["mrp"] * (1 - inv["discount_pct"] / 100), -1)
    inv["current_price"] = _dynamic_price(inv["base_price"], inv["stock_qty"])


def set_custom_image(product_id: int, image_bytes: bytes, ext: str) -> str:
    """Admin action: upload a real product photo for a specific product.
    Saves the file under assets/custom_images/ and updates the live
    in-memory catalog so every view (product card, product page, cart,
    related products) picks up the real photo immediately — no separate
    regeneration step needed."""
    import os
    custom_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "custom_images")
    os.makedirs(custom_dir, exist_ok=True)
    ext = ext.lower().lstrip(".")
    if ext not in ("jpg", "jpeg", "png", "webp"):
        ext = "jpg"
    filename = f"p{product_id}.{ext}"
    filepath = os.path.join(custom_dir, filename)
    with open(filepath, "wb") as f:
        f.write(image_bytes)

    rel_path = f"assets/custom_images/{filename}"
    st.session_state.inventory[product_id]["image"] = rel_path
    return rel_path


def remove_custom_image(product_id: int):
    """Admin action: revert a product back to its generated placeholder image."""
    inv = st.session_state.inventory[product_id]
    inv["image"] = inv.get("generated_image", inv["image"])
