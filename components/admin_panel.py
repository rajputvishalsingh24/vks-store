"""
admin_panel.py
---------------
The Admin Dashboard half of the app (rendered as the second "part" of the
same main page, alongside the customer Storefront). Gated behind a simple
demo login. Lets the store owner:

  - See live KPIs (revenue, orders, stock health)
  - Manage inventory (restock, price overrides)
  - Upload a REAL product photo for any product (replaces the generated
    placeholder immediately, live, across the whole storefront)
  - View all orders placed this session
  - Review bulk-discount tiers & festive campaigns
  - See / tweak customer-care contact settings (session-only demo)
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px

from config.settings import (
    ADMIN_USERNAME, ADMIN_PASSWORD, BULK_DISCOUNT_TIERS, FESTIVE_CAMPAIGNS,
    CUSTOMER_CARE_NUMBER, CUSTOMER_CARE_HOURS, CUSTOMER_CARE_EMAIL,
)
from utils.inventory import get_all_products_df, restock, set_product_price, set_custom_image, remove_custom_image


def render_admin_login():
    st.markdown("## 🔐 Admin Login")
    st.caption("Demo credentials — username: `admin`  ·  password: `admin123`")
    with st.form("admin_login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log In", type="primary", use_container_width=True)
    if submitted:
        if u == ADMIN_USERNAME and p == ADMIN_PASSWORD:
            st.session_state.admin_authed = True
            st.rerun()
        else:
            st.error("Invalid username or password.")


def render_admin_dashboard():
    top_l, top_r = st.columns([4, 1])
    with top_l:
        st.markdown("## 🔐 Admin Dashboard")
    with top_r:
        if st.button("Log Out", use_container_width=True):
            st.session_state.admin_authed = False
            st.rerun()

    tabs = st.tabs(["📊 Overview", "🖼️ Products & Photos", "📦 Inventory", "🧾 Orders", "🎁 Discounts & Campaigns", "⚙️ Settings"])

    with tabs[0]:
        _render_overview()
    with tabs[1]:
        _render_products_photos()
    with tabs[2]:
        _render_inventory()
    with tabs[3]:
        _render_orders()
    with tabs[4]:
        _render_discounts_campaigns()
    with tabs[5]:
        _render_settings()


# ---------------------------------------------------------------------
def _render_overview():
    all_df = get_all_products_df()
    orders = st.session_state.get("orders", [])

    total_revenue = sum(o["amount"] for o in orders)
    total_orders = len(orders)
    total_units_sold = sum(o["total_qty"] for o in orders)
    avg_order_value = (total_revenue / total_orders) if total_orders else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Revenue (this session)", f"₹{total_revenue:,.0f}")
    k2.metric("Orders Placed", total_orders)
    k3.metric("Units Sold", total_units_sold)
    k4.metric("Avg. Order Value", f"₹{avg_order_value:,.0f}")

    k5, k6, k7, k8 = st.columns(4)
    k5.metric("Total SKUs", len(all_df))
    k6.metric("Units in Stock", int(all_df["stock_qty"].sum()))
    k7.metric("Out of Stock SKUs", int((all_df["stock_qty"] <= 0).sum()))
    k8.metric("Low Stock SKUs", int((all_df["stock_status"] == "Low Stock").sum()))

    c1, c2 = st.columns(2)
    with c1:
        cat_revenue = all_df.assign(revenue=all_df["sold_total"] * all_df["current_price"]) \
            .groupby("category")["revenue"].sum().reset_index().sort_values("revenue", ascending=False)
        fig = px.bar(cat_revenue, x="category", y="revenue", title="Lifetime Revenue by Category (simulated)")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e5e7eb")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        if orders:
            odf = pd.DataFrame([{"order_id": o["order_id"], "amount": o["amount"], "method": o["method"]} for o in orders])
            fig2 = px.pie(odf, names="method", values="amount", title="Revenue by Payment Method (this session)", hole=0.45)
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#e5e7eb")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No orders placed yet this session — place a test order in the Storefront to see live charts here.")


# ---------------------------------------------------------------------
def _render_products_photos():
    st.markdown("### Upload a Real Product Photo")
    st.caption(
        "Upload the actual phone/laptop/etc. photo for any product below. "
        "It replaces the generated image immediately, everywhere in the store. "
        "⚠️ Only upload images you have the rights to use."
    )
    all_df = get_all_products_df()

    search = st.text_input("Search product by name", key="admin_photo_search")
    view_df = all_df
    if search:
        view_df = view_df[view_df["name"].str.contains(search, case=False)]

    for _, row in view_df.head(12).iterrows():
        pid = int(row["product_id"])
        c1, c2, c3 = st.columns([1, 2, 2])
        with c1:
            st.image(row["image"], use_container_width=True)
        with c2:
            st.markdown(f"**{row['name']}**")
            st.caption(f"{row['category']} · {row['brand']}")
            is_custom = row["image"] != row.get("generated_image", row["image"])
            if is_custom:
                st.markdown('<span class="badge badge-green">Real photo uploaded</span>', unsafe_allow_html=True)
                if st.button("Revert to generated image", key=f"revert_{pid}"):
                    remove_custom_image(pid)
                    st.rerun()
            else:
                st.markdown('<span class="badge badge-blue">Generated placeholder</span>', unsafe_allow_html=True)
        with c3:
            uploaded = st.file_uploader(
                "Upload real photo (jpg/png)", type=["jpg", "jpeg", "png", "webp"],
                key=f"upload_{pid}", label_visibility="collapsed",
            )
            if uploaded is not None:
                ext = uploaded.name.split(".")[-1]
                set_custom_image(pid, uploaded.getvalue(), ext)
                st.success("Photo updated!")
                st.rerun()
        st.markdown('<hr class="custom">', unsafe_allow_html=True)


# ---------------------------------------------------------------------
def _render_inventory():
    all_df = get_all_products_df()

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

    st.markdown("### Manage Stock & Pricing (Live)")
    search = st.text_input("Search product to manage", key="admin_inv_search")
    view_df = all_df
    if search:
        view_df = view_df[view_df["name"].str.contains(search, case=False)]

    for _, row in view_df.head(15).iterrows():
        pid = int(row["product_id"])
        c1, c2, c3, c4, c5 = st.columns([2.2, 1, 1, 1, 1])
        c1.write(f"**{row['name']}** ({row['category']})")
        c2.write(f"Stock: {row['stock_qty']}")
        c3.write(f"Price: ₹{row['current_price']:,.0f}")
        with c4:
            if st.button("Restock +20", key=f"restock_{pid}"):
                restock(pid, 20)
                st.rerun()
        with c5:
            with st.popover("Edit Price"):
                new_mrp = st.number_input("MRP", value=float(row["mrp"]), key=f"mrp_{pid}")
                new_disc = st.number_input("Discount %", value=float(row["discount_pct"]), min_value=0.0, max_value=90.0, key=f"disc_{pid}")
                if st.button("Save", key=f"save_price_{pid}"):
                    set_product_price(pid, new_mrp=new_mrp, new_discount_pct=new_disc)
                    st.rerun()

    st.markdown("### Full Inventory Table")
    st.dataframe(
        all_df[["product_id", "name", "category", "brand", "stock_qty", "stock_status", "current_price", "mrp", "sold_total"]],
        use_container_width=True, height=350,
    )


# ---------------------------------------------------------------------
def _render_orders():
    orders = st.session_state.get("orders", [])
    st.markdown(f"### All Orders ({len(orders)} this session)")
    if not orders:
        st.info("No orders placed yet.")
        return
    for order in orders:
        with st.container():
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.write(f"**Order {order['order_id']}** — {order['timestamp']} — {'BULK' if order['total_qty']>=10 else 'Standard'}")
            for line in order["items"]:
                st.write(f"- {line['name']} × {line['qty']}")
            st.write(f"Paid ₹{order['amount']:,.2f} via {order['method']} ({order['masked_detail']}) · Status: ✅ {order['status']}")
            st.markdown('</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------
def _render_discounts_campaigns():
    st.markdown("### Bulk Discount Tiers")
    st.caption("Applies additively on top of each product's normal discount. Configure in `config/settings.py`.")
    tiers_df = pd.DataFrame(BULK_DISCOUNT_TIERS)
    tiers_df["max_qty"] = tiers_df["max_qty"].apply(lambda v: "∞" if pd.isna(v) else str(int(v)))
    tiers_df["min_qty"] = tiers_df["min_qty"].astype(str)
    st.dataframe(tiers_df.rename(columns={"min_qty": "Min Qty", "max_qty": "Max Qty", "extra_pct": "Extra Discount %"}),
                 use_container_width=True, hide_index=True)

    st.markdown("### Festive / Seasonal Campaigns")
    for camp in FESTIVE_CAMPAIGNS:
        st.markdown(
            f"""<div class="glass-card" style="border-left:4px solid {camp['color']};margin-bottom:10px;">
            <b>{camp['title']}</b> — {camp['subtitle']}<br>
            <span style="color:#94a3b8;">{camp['message']}</span><br>
            Coupon: <b>{camp['code']}</b> · Window: {camp['start']} → {camp['end']}
            </div>""",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------
def _render_settings():
    st.markdown("### Customer Care Settings (session preview only)")
    st.caption("Persist changes by editing `config/settings.py` directly.")
    st.text_input("Customer Care Number", value=CUSTOMER_CARE_NUMBER, disabled=True)
    st.text_input("Support Hours", value=CUSTOMER_CARE_HOURS, disabled=True)
    st.text_input("Support Email", value=CUSTOMER_CARE_EMAIL, disabled=True)
    st.info("To change these permanently, edit `CUSTOMER_CARE_NUMBER` etc. in `config/settings.py`.")
