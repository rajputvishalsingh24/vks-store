"""
payment.py
----------
A DUMMY payment system. No real money movement, no real gateway, no real
card/UPI validation happens anywhere in this file — everything here is a
simulation for demo/checkout-flow purposes only.
"""

import time
import random
import string
import streamlit as st


def generate_order_id() -> str:
    return "ORD" + "".join(random.choices(string.digits, k=10))


def generate_txn_id() -> str:
    return "TXN" + "".join(random.choices(string.ascii_uppercase + string.digits, k=12))


def simulate_payment(method: str, amount: float, details: dict) -> dict:
    """
    Simulates contacting a payment gateway. Always "succeeds" (this is a
    dummy system for demo purposes — plug a real gateway SDK in here for
    production use). Returns a fake transaction receipt.
    """
    with st.spinner(f"Processing your {method} payment of ₹{amount:,.2f}... (simulated)"):
        time.sleep(1.4)

    return {
        "status": "SUCCESS",
        "method": method,
        "amount": amount,
        "txn_id": generate_txn_id(),
        "order_id": generate_order_id(),
        "masked_detail": _mask(method, details),
        "timestamp": time.strftime("%d %b %Y, %I:%M %p"),
    }


def _mask(method: str, details: dict) -> str:
    if method == "Credit / Debit Card":
        card = details.get("card_number", "0000000000000000")
        digits = "".join(ch for ch in card if ch.isdigit())
        return f"Card ending {digits[-4:] if len(digits) >= 4 else '0000'}"
    if method == "UPI":
        return details.get("upi_id", "demo@upi")
    if method == "Net Banking":
        return details.get("bank", "Demo Bank")
    if method == "Cash on Delivery":
        return "Pay on delivery"
    if method == "Wallet":
        return details.get("wallet", "Demo Wallet")
    return "N/A"


PAYMENT_METHODS = ["UPI", "Credit / Debit Card", "Net Banking", "Wallet", "Cash on Delivery"]

BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank", "Punjab National Bank"]
WALLETS = ["Paytm", "PhonePe Wallet", "Amazon Pay", "Mobikwik"]
