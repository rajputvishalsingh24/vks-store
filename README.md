# ElectroHub — Retail Electronics Storefront (Streamlit Demo)

A Python/Streamlit e-commerce demo for an electronics retail store, built with
Pandas, NumPy, Pillow, Plotly and OpenPyXL.

> **Scope note:** This is a fully working, self-contained demo store (150
> products across 17 categories) built around the specific features you
> asked for — it is not the full 10,000-product / 1M-transaction / 20-dashboard
> enterprise platform described in the original master prompt, which is too
> large to hand-generate in one pass. The architecture (live inventory,
> config-driven pricing/discounts, modular utils/components) is built to be
> extended toward that larger spec.

## ✅ Features in this build

- **Unique product photo for every product** — generated offline with
  Pillow (a distinct silhouette per category + a distinct accent color per
  product), no external images/internet required.
- **Live inventory management** — stock is held in `st.session_state` and
  decremented the moment an order is paid for. Stock badges (`High / Medium
  / Low / Out of Stock`) and prices update immediately everywhere in the app.
- **Inventory-driven dynamic pricing** — high stock → lower price, low
  stock → higher price, out of stock → purchase disabled.
- **Bulk discount, additive** — an extra % off (5–20%, tiered by quantity,
  minimum qty 10) is applied **on top of** each product's normal discount,
  never replacing it. See `config/settings.py` → `BULK_DISCOUNT_TIERS`.
- **Festive / seasonal popup offers** — Independence Day, Diwali, New Year,
  Republic Day + a rotating Flash Sale fallback. Shown once per session
  automatically, or any time via the sidebar "Preview Festive Popup" button.
  Fully configurable in `config/settings.py` → `FESTIVE_CAMPAIGNS`.
- **Dummy payment system** — UPI / Card / Net Banking / Wallet / Cash on
  Delivery, all simulated (`utils/payment.py`). No real payment gateway or
  real money is involved anywhere.
- **Purchase celebrations**
  - Single-item order → `st.balloons()` + a happy chime sound + congrats message.
  - Bulk order (qty ≥ 10) → an on-screen firecracker/confetti burst + a
    cracker sound + a bigger congrats message.
  - Sounds are pre-generated WAV files (synthesized, no internet) in
    `assets/sounds/`.
- **Customer care number** shown in the sidebar, product page, and order
  receipt: **+91 95693 03799**.
- **Live inventory dashboard** with Plotly charts + a manual restock action.

## 📁 Project Structure

```
project/
├── app.py                     # Main Streamlit app (routes all pages)
├── components/
│   ├── product_card.py        # Reusable product card widget
│   └── festive_popup.py       # Festive offer modal
├── utils/
│   ├── inventory.py           # Live inventory manager (session_state)
│   ├── pricing.py              # Normal + bulk discount math
│   ├── payment.py               # Dummy payment simulator
│   └── celebrations.py         # Balloons/crackers + sound effects
├── config/
│   └── settings.py             # Customer care, theme, bulk tiers, festive campaigns
├── data/
│   ├── generate_data.py        # Builds the product catalog (products.csv)
│   ├── generate_images.py      # Generates a unique image per product
│   ├── generate_sounds.py      # Synthesizes celebration sound effects
│   └── products.csv            # Generated catalog (auto-created on first run)
├── assets/
│   ├── images/                 # Generated product photos (one per product)
│   ├── sounds/                 # happy_chime.wav, cracker_burst.wav
│   └── css/style.css           # Dark glassmorphism theme
├── .streamlit/config.toml      # Streamlit theme config
├── requirements.txt
├── .gitignore
└── README.md
```

## 🚀 Setup (VS Code / local)

1. **Install Python 3.10+** if you don't have it.
2. Open this folder in VS Code.
3. Create a virtual environment (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the app:
   ```bash
   streamlit run app.py
   ```
6. On first run, the app auto-generates the product catalog, product
   images, and sound effects (takes a few seconds) — subsequent runs reuse
   the generated files.
7. Open the local URL Streamlit prints (usually `http://localhost:8501`).

## 📸 Adding Real Product Photos (no login needed)

The easiest way: just drop image files into `assets/real_photos/`.

1. Open `assets/real_photos/HOW_TO_NAME_YOUR_PHOTOS.csv` — it lists every
   product with two acceptable filenames for its photo (by ID, or by name).
2. Save your real photo into `assets/real_photos/` using **either** name, e.g.:
   - `1001.jpg` (matches by product ID), **or**
   - `samsung_galaxy_s24.jpg` (matches by product name)
3. Restart the app (`streamlit run app.py`). That product now shows your
   real photo everywhere in the store automatically — no admin login, no
   extra clicks.

You can also upload photos live (while the app is running, no restart)
via the **Admin Dashboard → 🖼️ Products & Photos** tab if you prefer a
point-and-click way instead of dropping files into a folder.

⚠️ Only use photos you have the rights to use — real product photos from
manufacturers/retailers are copyrighted.

## 🎛️ Customizing

Everything is configurable without touching app logic:

- **Customer care number / email / hours** → `config/settings.py`
- **Bulk discount tiers** → `config/settings.py` → `BULK_DISCOUNT_TIERS`
- **Festive campaigns (dates, message, coupon code, color)** →
  `config/settings.py` → `FESTIVE_CAMPAIGNS`
- **Theme colors** → `config/settings.py` → `THEME` and `assets/css/style.css`
- **Product catalog (categories, brands, price ranges)** →
  `data/generate_data.py` → `CATALOG`. Delete `data/products.csv` and rerun
  the app to regenerate with your changes.

## ⚠️ Important notes

- The payment system is **100% simulated** — no real gateway, card
  validation, or money movement occurs. Swap `utils/payment.py`'s
  `simulate_payment()` for a real gateway SDK (Razorpay/Stripe/etc.) before
  any production use.
- Inventory/orders reset when the Streamlit session ends (in-memory demo
  state) — plug in a real database (SQLite/Postgres) for persistence.
