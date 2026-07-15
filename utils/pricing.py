"""
pricing.py
----------
Handles the price math shown on every product card / product page / cart:

  MRP  ->  Current (inventory-driven dynamic) Price  ->  + Bulk Discount
                                                          (extra %, additive,
                                                           only when qty >= 10)

The bulk discount is always ADDITIONAL to whatever normal discount already
applies — it is applied on top of the already-discounted current price,
never replacing it.
"""

from config.settings import get_bulk_discount_pct


def price_breakdown(mrp: float, current_price: float, quantity: int = 1):
    """
    Returns a dict describing the full price breakdown for `quantity`
    units of a product whose listing price (after the normal / dynamic
    discount) is `current_price`.
    """
    normal_discount_pct = round((1 - current_price / mrp) * 100) if mrp else 0
    bulk_pct = get_bulk_discount_pct(quantity)

    unit_price_after_bulk = round(current_price * (1 - bulk_pct / 100), 2)
    subtotal_at_mrp = mrp * quantity
    final_total = unit_price_after_bulk * quantity
    total_saved = subtotal_at_mrp - final_total
    effective_discount_pct = round((1 - unit_price_after_bulk / mrp) * 100) if mrp else 0

    return {
        "mrp": mrp,
        "current_price": current_price,
        "normal_discount_pct": normal_discount_pct,
        "quantity": quantity,
        "bulk_discount_pct": bulk_pct,
        "unit_price_after_bulk": unit_price_after_bulk,
        "subtotal_at_mrp": round(subtotal_at_mrp, 2),
        "final_total": round(final_total, 2),
        "total_saved": round(total_saved, 2),
        "effective_discount_pct": effective_discount_pct,
        "is_bulk": bulk_pct > 0,
    }


def next_bulk_tier_hint(quantity: int):
    """Small nudge shown on the product page e.g. 'Add 4 more for extra 10% off'."""
    from config.settings import BULK_DISCOUNT_TIERS
    for tier in BULK_DISCOUNT_TIERS:
        if quantity < tier["min_qty"]:
            needed = tier["min_qty"] - quantity
            return f"Add {needed} more to unlock an extra {tier['extra_pct']}% OFF (bulk pricing, min qty {tier['min_qty']})"
    return None
