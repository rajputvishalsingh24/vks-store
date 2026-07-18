"""
ElectroHub — Retail Electronics Storefront (Streamlit demo)
=============================================================
Entry point. Run with:
    pip install -r requirements.txt
    streamlit run app.py

Features implemented in this build:
  - Live/dynamic inventory (stock decreases in real time as orders are
    placed; prices adjust automatically based on remaining stock)
  - Unique generated product photo for every single product
  - Bulk discount stacked ON TOP of each product's normal discount
  - Festive/seasonal popup offers (Independence Day, Diwali, New Year, etc.)
  - Dummy/simulated payment gateway (UPI, Card, Net Banking, Wallet, COD)
  - Purchase celebrations:
      single item  -> balloons + happy chime sound
      bulk (10+)   -> on-screen cracker burst + cracker sound
  - Customer care number shown throughout the app
"""

import os
import sys
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(__file__))

from config.settings import (
    CUSTOMER_CARE_NUMBER, CUSTOMER_CARE_HOURS, CUSTOMER_CARE_EMAIL, THEME,
)
from utils.inventory import init_inventory, get_all_products_df, get_product, deduct_stock
from utils.pricing import price_breakdown, next_bulk_tier_hint
from utils.payment import simulate_payment, PAYMENT_METHODS, BANKS, WALLETS
from utils.celebrations import celebrate_single_purchase, celebrate_bulk_purchase
from components.product_card import render_product_card
from components.festive_popup import maybe_show_festive_popup
from components.admin_panel import render_admin_login, render_admin_dashboard

BASE_DIR = os.path.dirname(__file__)
DATA_CSV = os.path.join(BASE_DIR, "data", "products.csv")

st.set_page_config(page_title="ElectroHub — Electronics Store", page_icon="🛒", layout="wide")

# ---------------------------------------------------------------------
# First-run data / asset generation (images, sounds, catalog)
# ---------------------------------------------------------------------
if not os.path.exists(DATA_CSV):
    with st.spinner("First-time setup: generating product catalog, images & sounds..."):
        sys.path.insert(0, os.path.join(BASE_DIR, "data"))
        import generate_data
        import generate_sounds
        generate_data.build_catalog(n_per_model=2).to_csv(DATA_CSV, index=False)
        generate_sounds.make_happy_chime()
        generate_sounds.make_cracker_burst()

# ---------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------
css_path = os.path.join(BASE_DIR, "assets", "css", "style.css")
with open(css_path) as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ---------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------
if "page" not in st.session_state:
    st.session_state.page = "home"
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "orders" not in st.session_state:
    st.session_state.orders = []
if "show_festive_popup" not in st.session_state:
    st.session_state.show_festive_popup = True  # auto-show once per session
if "active_coupon" not in st.session_state:
    st.session_state.active_coupon = None
if "selected_product" not in st.session_state:
    st.session_state.selected_product = None
if "last_celebration" not in st.session_state:
    st.session_state.last_celebration = None
if "app_mode" not in st.session_state:
    st.session_state.app_mode = "store"
if "admin_authed" not in st.session_state:
    st.session_state.admin_authed = False

df = pd.read_csv(DATA_CSV)
init_inventory(df)

CATEGORIES = sorted(df["category"].unique().tolist())

# ---------------------------------------------------------------------
# Sidebar — nav, customer care, festive preview, cart summary
# ---------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🛒 ElectroHub")
    st.caption("Your Trusted Electronics Store")

    st.markdown("#### App Section")
    m1, m2 = st.columns(2)
    with m1:
        if st.button("🛍️ Storefront", use_container_width=True,
                      type="primary" if st.session_state.app_mode == "store" else "secondary"):
            st.session_state.app_mode = "store"; st.rerun()
    with m2:
        if st.button("🔐 Admin", use_container_width=True,
                      type="primary" if st.session_state.app_mode == "admin" else "secondary"):
            st.session_state.app_mode = "admin"; st.rerun()
    st.markdown("---")

    if st.session_state.app_mode == "store":
        if st.button("🏠 Home", use_container_width=True):
            st.session_state.page = "home"; st.rerun()
        if st.button("🧾 Cart", use_container_width=True):
            st.session_state.page = "cart"; st.rerun()
        if st.button("📦 My Orders", use_container_width=True):
            st.session_state.page = "orders"; st.rerun()
        if st.button("📊 Live Inventory Dashboard", use_container_width=True):
            st.session_state.page = "inventory"; st.rerun()

        st.markdown("---")
        st.markdown("#### Shop by Category")
        for cat in CATEGORIES:
            if st.button(cat, key=f"nav_{cat}", use_container_width=True):
                st.session_state.page = "category"
                st.session_state.selected_category = cat
                st.rerun()

        st.markdown("---")
        cart_qty = sum(st.session_state.cart.values())
        st.markdown(f"🛍️ **Cart:** {cart_qty} item(s)")

        st.markdown("---")
        st.markdown("#### 🎁 Festive Offers")
        if st.button("Preview Festive Popup", use_container_width=True):
            maybe_show_festive_popup(force=True)
        if st.session_state.active_coupon:
            st.success(f"Coupon **{st.session_state.active_coupon}** applied!")
    else:
        st.markdown("#### 🔐 Admin Session")
        if st.session_state.admin_authed:
            st.success("Logged in as admin")
        else:
            st.warning("Not logged in")

    st.markdown("---")
    st.markdown("#### 📞 Customer Care")
    st.markdown(
        f"""<div class="care-box">
        <b>Helpline:</b> {CUSTOMER_CARE_NUMBER}<br>
        <b>Hours:</b> {CUSTOMER_CARE_HOURS}<br>
        <b>Email:</b> {CUSTOMER_CARE_EMAIL}
        </div>""",
        unsafe_allow_html=True,
    )

# Auto festive popup (once per session, storefront only)
if st.session_state.app_mode == "store":
    maybe_show_festive_popup()


# =======================================================================
# PAGE: HOME
# =======================================================================
def page_home():
    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">Power Up Your World ⚡</div>
            <div class="hero-sub">Smartphones · Laptops · TVs · Gaming · Audio & more — live prices, live stock, unbeatable bulk deals.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    from config.settings import get_active_campaign
    camp = get_active_campaign()
    if camp:
        st.markdown(
            f"""<div class="festive-banner" style="background:{camp['color']};">
            {camp['title']} — {camp['message']} Use code <b>{camp['code']}</b>
            </div>""",
            unsafe_allow_html=True,
        )

    all_df = get_all_products_df()

    st.markdown("### 🔥 Today's Deals")
    deals = all_df.sort_values("discount_pct", ascending=False).head(8)
    _render_grid(deals, "deal")

    st.markdown("### ⭐ Top Rated")
    top_rated = all_df.sort_values("rating", ascending=False).head(8)
    _render_grid(top_rated, "top")

    st.markdown("### 🏆 Best Sellers")
    best = all_df.sort_values("sold_total", ascending=False).head(8)
    _render_grid(best, "best")


def _render_grid(data: pd.DataFrame, prefix: str, n_cols: int = 4):
    rows = [data.iloc[i:i + n_cols] for i in range(0, len(data), n_cols)]
    for row in rows:
        cols = st.columns(n_cols)
        for col, (_, prod) in zip(cols, row.iterrows()):
            with col:
                render_product_card(prod.to_dict(), key_prefix=prefix)


# =======================================================================
# PAGE: CATEGORY
# =======================================================================
def page_category():
    cat = st.session_state.get("selected_category", CATEGORIES[0])
    st.markdown(f"## {cat}")
    all_df = get_all_products_df()
    cat_df = all_df[all_df["category"] == cat]

    c1, c2, c3 = st.columns(3)
    with c1:
        sort_by = st.selectbox("Sort by", ["Popularity", "Price: Low to High", "Price: High to Low", "Rating"])
    with c2:
        brands = ["All"] + sorted(cat_df["brand"].unique().tolist())
        brand_filter = st.selectbox("Brand", brands)
    with c3:
        max_price = int(cat_df["current_price"].max())
        price_cap = st.slider("Max price (₹)", 0, max_price, max_price)

    if brand_filter != "All":
        cat_df = cat_df[cat_df["brand"] == brand_filter]
    cat_df = cat_df[cat_df["current_price"] <= price_cap]

    if sort_by == "Price: Low to High":
        cat_df = cat_df.sort_values("current_price")
    elif sort_by == "Price: High to Low":
        cat_df = cat_df.sort_values("current_price", ascending=False)
    elif sort_by == "Rating":
        cat_df = cat_df.sort_values("rating", ascending=False)
    else:
        cat_df = cat_df.sort_values("sold_total", ascending=False)

    st.caption(f"{len(cat_df)} products found")
    _render_grid(cat_df, "cat")


# =======================================================================
# PAGE: PRODUCT DETAIL
# =======================================================================
def page_product():
    pid = st.session_state.selected_product
    if pid is None:
        st.session_state.page = "home"; st.rerun(); return
    product = get_product(pid)

    left, right = st.columns([1, 1.3])
    with left:
        st.image(product["image"], use_container_width=True)
    with right:
        st.markdown(f"## {product['name']}")
        st.caption(f"Brand: {product['brand']}  ·  Category: {product['category']}")
        st.markdown(f"⭐ **{product['rating']}** ({product['reviews']:,} reviews)")

        qty = st.number_input("Quantity", min_value=1, max_value=max(product["stock_qty"], 1), value=1, step=1)
        pb = price_breakdown(product["mrp"], product["current_price"], quantity=qty)

        st.markdown(
            f'<span class="price-now">₹{pb["unit_price_after_bulk"]:,.0f}</span>'
            f'<span class="price-mrp">₹{pb["mrp"]:,.0f}</span>'
            f'<span class="discount-pill">{pb["effective_discount_pct"]}% off total</span>',
            unsafe_allow_html=True,
        )
        st.caption(
            f"Normal discount: {pb['normal_discount_pct']}%"
            + (f"  +  Bulk discount: {pb['bulk_discount_pct']}% (additional, on {qty} units)" if pb["is_bulk"] else "")
        )

        hint = next_bulk_tier_hint(qty)
        if hint:
            st.info(f"💡 {hint}")

        status_color = {"High Stock": "🟢", "Medium Stock": "🔵", "Low Stock": "🟠", "Out of Stock": "🔴"}
        st.markdown(f"{status_color.get(product['stock_status'],'⚪')} **{product['stock_status']}** — {product['stock_qty']} units left (live)")
        st.caption(f"Sold today: {st.session_state.sold_today_live.get(pid,0)}  ·  Total sold: {product['sold_total']:,}")

        st.markdown(f"**Warranty:** {product['warranty']}  ·  **Seller:** {product['seller']}")
        st.markdown(f"**Delivery:** Estimated in 2-5 business days")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Add to Cart 🛒", use_container_width=True, disabled=product["stock_qty"] <= 0):
                st.session_state.cart[pid] = st.session_state.cart.get(pid, 0) + qty
                st.toast("Added to cart!", icon="🛒")
        with c2:
            if st.button("Buy Now ⚡", use_container_width=True, type="primary", disabled=product["stock_qty"] <= 0):
                st.session_state.cart = {pid: qty}
                st.session_state.page = "checkout"
                st.rerun()

        with st.expander("📞 Need help with this product?"):
            st.write(f"Call our customer care at **{CUSTOMER_CARE_NUMBER}** ({CUSTOMER_CARE_HOURS}).")

    st.markdown("---")
    st.markdown("### Related Products")
    all_df = get_all_products_df()
    related = all_df[(all_df["category"] == product["category"]) & (all_df["product_id"] != pid)].head(4)
    _render_grid(related, "related", n_cols=4)


# =======================================================================
# PAGE: CART
# =======================================================================
def page_cart():
    st.markdown("## 🧾 Your Cart")
    cart = st.session_state.cart
    if not cart:
        st.info("Your cart is empty. Go add some great deals!")
        return

    total = 0.0
    total_saved = 0.0
    for pid, qty in list(cart.items()):
        product = get_product(pid)
        pb = price_breakdown(product["mrp"], product["current_price"], quantity=qty)
        total += pb["final_total"]
        total_saved += pb["total_saved"]

        c1, c2, c3, c4 = st.columns([0.8, 2.5, 1.3, 1])
        with c1:
            st.image(product["image"], use_container_width=True)
        with c2:
            st.markdown(f"**{product['name']}**")
            st.caption(f"₹{pb['unit_price_after_bulk']:,.0f} / unit"
                       + (f"  (incl. extra {pb['bulk_discount_pct']}% bulk off)" if pb["is_bulk"] else ""))
        with c3:
            new_qty = st.number_input("Qty", min_value=1, max_value=max(product["stock_qty"], 1),
                                       value=min(qty, max(product["stock_qty"], 1)), key=f"qty_{pid}")
            if new_qty != qty:
                st.session_state.cart[pid] = new_qty
                st.rerun()
        with c4:
            st.markdown(f"**₹{pb['final_total']:,.0f}**")
            if st.button("Remove", key=f"rm_{pid}"):
                del st.session_state.cart[pid]
                st.rerun()
        st.markdown('<hr class="custom">', unsafe_allow_html=True)

    colA, colB = st.columns([2, 1])
    with colB:
        st.markdown(f"**Total you save:** ₹{total_saved:,.0f}")
        st.markdown(f"### Order Total: ₹{total:,.0f}")
        if st.button("Proceed to Checkout", type="primary", use_container_width=True):
            st.session_state.page = "checkout"
            st.rerun()


# =======================================================================
# PAGE: CHECKOUT / DUMMY PAYMENT
# =======================================================================
def page_checkout():
    st.markdown("## 💳 Checkout")
    st.caption("⚠️ This is a DEMO payment system. No real transaction takes place.")
    cart = st.session_state.cart
    if not cart:
        st.info("Your cart is empty.")
        return

    total_qty = sum(cart.values())
    grand_total = 0.0
    for pid, qty in cart.items():
        product = get_product(pid)
        pb = price_breakdown(product["mrp"], product["current_price"], quantity=qty)
        grand_total += pb["final_total"]

    st.markdown("#### Order Summary")
    for pid, qty in cart.items():
        product = get_product(pid)
        pb = price_breakdown(product["mrp"], product["current_price"], quantity=qty)
        st.write(f"- {product['name']} × {qty} — ₹{pb['final_total']:,.0f}"
                 + (f" (bulk discount +{pb['bulk_discount_pct']}% applied)" if pb["is_bulk"] else ""))

    if total_qty >= 10:
        st.success(f"🎁 Bulk order detected ({total_qty} units) — extra bulk discount already applied above!")

    st.markdown(f"### Total Payable: ₹{grand_total:,.0f}")
    st.markdown("---")

    st.markdown("#### Select Payment Method")
    method = st.radio("Payment Method", PAYMENT_METHODS, horizontal=True, label_visibility="collapsed")

    details = {}
    if method == "Credit / Debit Card":
        c1, c2, c3 = st.columns(3)
        with c1:
            details["card_number"] = st.text_input("Card Number", value="4111 1111 1111 1111")
        with c2:
            st.text_input("Expiry (MM/YY)", value="12/29")
        with c3:
            st.text_input("CVV", value="123", type="password")
    elif method == "UPI":
        details["upi_id"] = st.text_input("UPI ID", value="yourname@upi")
    elif method == "Net Banking":
        details["bank"] = st.selectbox("Select Bank", BANKS)
    elif method == "Wallet":
        details["wallet"] = st.selectbox("Select Wallet", WALLETS)
    else:
        st.caption("Pay in cash when your order is delivered.")

    if st.button(f"Pay ₹{grand_total:,.0f}", type="primary", use_container_width=True):
        receipt = simulate_payment(method, grand_total, details)
        order_lines = []
        for pid, qty in cart.items():
            product = get_product(pid)
            deduct_stock(pid, qty)  # LIVE inventory update
            order_lines.append({"product_id": pid, "name": product["name"], "qty": qty})

        order = {**receipt, "items": order_lines, "total_qty": total_qty}
        st.session_state.orders.insert(0, order)
        st.session_state.cart = {}
        st.session_state.last_celebration = order
        st.session_state.page = "order_success"
        st.rerun()


# =======================================================================
# PAGE: ORDER SUCCESS (celebration)
# =======================================================================
def page_order_success():
    order = st.session_state.last_celebration
    if not order:
        st.session_state.page = "home"; st.rerun(); return

    names = ", ".join(l["name"] for l in order["items"])
    if order["total_qty"] >= 10:
        celebrate_bulk_purchase(names, order["total_qty"])
    else:
        celebrate_single_purchase(names)

    st.markdown("### 🧾 Payment Receipt (Simulated)")
    c1, c2 = st.columns(2)
    with c1:
        st.write(f"**Order ID:** {order['order_id']}")
        st.write(f"**Transaction ID:** {order['txn_id']}")
        st.write(f"**Paid via:** {order['method']} ({order['masked_detail']})")
    with c2:
        st.write(f"**Amount Paid:** ₹{order['amount']:,.2f}")
        st.write(f"**Date:** {order['timestamp']}")
        st.write(f"**Status:** ✅ {order['status']}")

    st.info(f"📞 Questions about your order? Call customer care: **{CUSTOMER_CARE_NUMBER}**")

    if st.button("Continue Shopping", type="primary"):
        st.session_state.page = "home"
        st.rerun()


# =======================================================================
# PAGE: ORDERS HISTORY
# =======================================================================
def page_orders():
    st.markdown("## 📦 My Orders")
    if not st.session_state.orders:
        st.info("No orders yet.")
        return
    for order in st.session_state.orders:
        with st.container():
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.write(f"**Order {order['order_id']}** — {order['timestamp']}")
            for line in order["items"]:
                st.write(f"- {line['name']} × {line['qty']}")
            st.write(f"Paid ₹{order['amount']:,.2f} via {order['method']} · Status: ✅ {order['status']}")
            st.markdown('</div>', unsafe_allow_html=True)


# =======================================================================
# PAGE: LIVE INVENTORY DASHBOARD
# =======================================================================
def page_inventory():
    import plotly.express as px

    st.markdown("## 📊 Live Inventory Management")
    all_df = get_all_products_df()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total SKUs", len(all_df))
    k2.metric("Units in Stock", int(all_df["stock_qty"].sum()))
    k3.metric("Out of Stock SKUs", int((all_df["stock_qty"] <= 0).sum()))
    k4.metric("Low Stock SKUs", int((all_df["stock_status"] == "Low Stock").sum()))

    c1, c2 = st.columns(2)
    with c1:
        fig = px.pie(all_df, names="stock_status", title="Stock Status Distribution", hole=0.45,
                     color_discrete_sequence=["#22c55e", "#2563eb", "#f59e0b", "#ef4444"])
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e5e7eb")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        cat_stock = all_df.groupby("category")["stock_qty"].sum().reset_index().sort_values("stock_qty")
        fig2 = px.bar(cat_stock, x="stock_qty", y="category", orientation="h", title="Live Stock by Category")
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e5e7eb")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Manage Stock (Live)")
    search = st.text_input("Search product to restock")
    view_df = all_df
    if search:
        view_df = view_df[view_df["name"].str.contains(search, case=False)]

    for _, row in view_df.head(15).iterrows():
        c1, c2, c3, c4 = st.columns([2.5, 1, 1, 1])
        c1.write(f"**{row['name']}** ({row['category']})")
        c2.write(f"Stock: {row['stock_qty']}")
        c3.write(f"Price: ₹{row['current_price']:,.0f}")
        with c4:
            if st.button("Restock +20", key=f"restock_{row['product_id']}"):
                from utils.inventory import restock
                restock(int(row["product_id"]), 20)
                st.rerun()

    st.markdown("### Full Inventory Table")
    st.dataframe(
        all_df[["product_id", "name", "category", "brand", "stock_qty", "stock_status", "current_price", "mrp", "sold_total"]],
        use_container_width=True, height=350,
    )


# =======================================================================
# ROUTER
# =======================================================================
PAGES = {
    "home": page_home,
    "category": page_category,
    "product": page_product,
    "cart": page_cart,
    "checkout": page_checkout,
    "order_success": page_order_success,
    "orders": page_orders,
    "inventory": page_inventory,
}

if st.session_state.app_mode == "admin":
    if not st.session_state.admin_authed:
        render_admin_login()
    else:
        render_admin_dashboard()
else:
    PAGES.get(st.session_state.page, page_home)()

st.markdown("---")
st.caption(
    f"ElectroHub Demo Storefront · Customer Care: {CUSTOMER_CARE_NUMBER} · "
    "All payments on this site are simulated for demo purposes."
)
