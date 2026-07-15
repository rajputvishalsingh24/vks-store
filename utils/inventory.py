"""
inventory.py
------------
Live inventory manager. Product stock is loaded into Streamlit
session_state once per session and mutated in place whenever an order is
placed, so stock counts, stock-status badges, and dynamic pricing update
immediately/live across the whole app (product grid, product page,
cart, dashboards) without a page reload.
"""

import streamlit as st
import pandas as pd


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


def init_inventory(df: pd.DataFrame):
    """Load the product catalog into live session state exactly once."""
    if "inventory" not in st.session_state:
        st.session_state.inventory = df.set_index("product_id").to_dict(orient="index")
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
