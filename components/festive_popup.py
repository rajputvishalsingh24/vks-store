"""
festive_popup.py
-----------------
Shows a festive / seasonal discount popup (Independence Day, Diwali,
New Year, Republic Day, or a rotating Flash Sale) using Streamlit's
native modal dialog. Shown once per session automatically, and can be
re-opened any time from the sidebar for demo purposes.
"""

import streamlit as st
from config.settings import get_active_campaign


def maybe_show_festive_popup(force: bool = False):
    campaign = get_active_campaign()
    if campaign is None:
        return

    if force:
        st.session_state.show_festive_popup = True

    if not st.session_state.get("show_festive_popup", False):
        return

    @st.dialog(campaign["title"])
    def _popup():
        st.markdown(f"### {campaign['subtitle']}")
        st.write(campaign["message"])
        st.markdown(
            f"""
            <div style="background:{campaign['color']}22;border:1px solid {campaign['color']};
                        border-radius:12px;padding:14px;text-align:center;margin-top:10px;">
                <span style="font-size:13px;color:#94a3b8;">Use coupon code</span><br>
                <span style="font-size:22px;font-weight:800;color:{campaign['color']};letter-spacing:2px;">
                    {campaign['code']}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Shop the Sale", use_container_width=True, type="primary"):
                st.session_state.show_festive_popup = False
                st.session_state.active_coupon = campaign["code"]
                st.session_state.page = "home"
                st.rerun()
        with col2:
            if st.button("Maybe Later", use_container_width=True):
                st.session_state.show_festive_popup = False
                st.rerun()

    _popup()
