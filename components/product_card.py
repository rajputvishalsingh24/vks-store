"""
product_card.py
----------------
Renders a single product card (image, name, live price/discount/bulk-badge,
rating, quick actions) — used on the Home grid, category pages, and search
results.
"""

import streamlit as st
from utils.pricing import price_breakdown


def render_product_card(product: dict, key_prefix: str):
    pid = product["product_id"]
    stock = product["stock_qty"]
    status = product["stock_status"]

    status_badge_map = {
        "High Stock": "badge-green",
        "Medium Stock": "badge-blue",
        "Low Stock": "badge-amber",
        "Out of Stock": "badge-red",
    }

    pb = price_breakdown(product["mrp"], product["current_price"], quantity=1)

    with st.container():
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.image(product["image"], use_container_width=True)
        st.markdown(f"**{product['name']}**")
        st.caption(f"{product['category']} · ⭐ {product['rating']} ({product['reviews']:,} reviews)")

        st.markdown(
            f'<span class="price-now">₹{pb["current_price"]:,.0f}</span>'
            f'<span class="price-mrp">₹{pb["mrp"]:,.0f}</span>'
            f'<span class="discount-pill">{pb["normal_discount_pct"]}% off</span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<span class="badge {status_badge_map.get(status, "badge-blue")}">{status}'
            f' ({stock} left)</span> '
            f'<span class="badge badge-green">+Bulk discount on 10+</span>',
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            if st.button("View", key=f"{key_prefix}_view_{pid}", use_container_width=True):
                st.session_state.page = "product"
                st.session_state.selected_product = pid
                st.rerun()
        with c2:
            disabled = stock <= 0
            if st.button("Add to Cart", key=f"{key_prefix}_add_{pid}", use_container_width=True, disabled=disabled):
                from utils.inventory import is_available
                cart = st.session_state.cart
                cart[pid] = cart.get(pid, 0) + 1
                st.toast(f"Added {product['name']} to cart", icon="🛒")
        st.markdown('</div>', unsafe_allow_html=True)
