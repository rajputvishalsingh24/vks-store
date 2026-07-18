"""
settings.py
-----------
Single source of truth for everything the business team should be able to
tweak without touching app logic: contact info, theme colors, bulk
discount tiers, and the festive/seasonal popup campaigns.
"""

from datetime import date

# ---------------------------------------------------------------------
# Customer care
# ---------------------------------------------------------------------
CUSTOMER_CARE_NUMBER = "+91 95693 03799"
CUSTOMER_CARE_HOURS = "Mon-Sun, 8:00 AM - 11:00 PM IST"
CUSTOMER_CARE_EMAIL = "support@electrohub.example"

# ---------------------------------------------------------------------
# Admin panel login (demo credentials — change before any real deployment)
# ---------------------------------------------------------------------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# ---------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------
THEME = {
    "bg_primary": "#0b0f14",
    "bg_secondary": "#121821",
    "card_bg": "rgba(255,255,255,0.04)",
    "accent_blue": "#2563eb",
    "accent_green": "#22c55e",
    "text_light": "#e5e7eb",
    "text_muted": "#94a3b8",
    "danger": "#ef4444",
    "warning": "#f59e0b",
}

# ---------------------------------------------------------------------
# Bulk discount tiers (STACK ON TOP of each product's normal discount)
# Quantity based, applies only when qty >= 10 as per business rules.
# ---------------------------------------------------------------------
BULK_DISCOUNT_TIERS = [
    {"min_qty": 10, "max_qty": 20, "extra_pct": 5},
    {"min_qty": 21, "max_qty": 50, "extra_pct": 10},
    {"min_qty": 51, "max_qty": 100, "extra_pct": 15},
    {"min_qty": 101, "max_qty": None, "extra_pct": 20},
]


def get_bulk_discount_pct(quantity: int) -> int:
    """Returns the additional bulk-discount percentage for a given quantity.
    Returns 0 if quantity < 10 (bulk pricing not applicable)."""
    for tier in BULK_DISCOUNT_TIERS:
        lo, hi = tier["min_qty"], tier["max_qty"]
        if quantity >= lo and (hi is None or quantity <= hi):
            return tier["extra_pct"]
    return 0


# ---------------------------------------------------------------------
# Festive / seasonal popup campaigns
# Each campaign is shown as a popup once per session when active
# (or forced on via the sidebar "Preview festive popup" control for demo).
# ---------------------------------------------------------------------
FESTIVE_CAMPAIGNS = [
    {
        "id": "independence_day",
        "title": "🇮🇳 Independence Day Sale",
        "subtitle": "Freedom Sale is LIVE!",
        "message": "Extra 15% OFF on Smartphones, Laptops & Smart TVs. Celebrate with savings!",
        "code": "FREEDOM15",
        "start": (8, 10),   # (month, day)
        "end": (8, 17),
        "color": "#ff9933",
    },
    {
        "id": "diwali",
        "title": "🪔 Diwali Dhamaka",
        "subtitle": "Festival of Lights, Festival of Savings",
        "message": "Up to 40% OFF storewide + Bonus cashback on every order.",
        "code": "DIWALI40",
        "start": (10, 15),
        "end": (11, 5),
        "color": "#f59e0b",
    },
    {
        "id": "new_year",
        "title": "🎉 New Year Mega Sale",
        "subtitle": "Start the year with an upgrade",
        "message": "Flat 25% OFF on Gaming Consoles & Headphones. Limited time only!",
        "code": "NEWYEAR25",
        "start": (12, 28),
        "end": (1, 5),
        "color": "#22c55e",
    },
    {
        "id": "republic_day",
        "title": "🎆 Republic Day Sale",
        "subtitle": "Proud & Saving",
        "message": "Special Republic Day discounts across every category.",
        "code": "REPUBLIC26",
        "start": (1, 22),
        "end": (1, 27),
        "color": "#2563eb",
    },
    {
        "id": "flash_demo",
        "title": "⚡ Flash Sale",
        "subtitle": "Next 24 hours only",
        "message": "Extra 10% OFF site-wide. Grab it before the timer runs out!",
        "code": "FLASH10",
        "start": (1, 1),
        "end": (12, 31),  # always eligible as a fallback/demo campaign
        "color": "#ef4444",
    },
]


def _in_window(today: date, start, end) -> bool:
    s_month, s_day = start
    e_month, e_day = end
    start_d = (s_month, s_day)
    end_d = (e_month, e_day)
    today_d = (today.month, today.day)
    if start_d <= end_d:
        return start_d <= today_d <= end_d
    # window wraps around year-end (e.g. Dec 28 - Jan 5)
    return today_d >= start_d or today_d <= end_d


def get_active_campaign(today: date = None):
    """Returns the first festive campaign whose date window includes today,
    excluding the always-on flash-sale fallback unless nothing else matches."""
    today = today or date.today()
    fallback = None
    for camp in FESTIVE_CAMPAIGNS:
        if camp["id"] == "flash_demo":
            fallback = camp
            continue
        if _in_window(today, camp["start"], camp["end"]):
            return camp
    return fallback
