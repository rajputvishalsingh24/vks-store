"""
generate_images.py
------------------
Generates a unique, realistic-looking product "photo" for every product in
the catalog, entirely offline using Pillow (no internet / stock photos
required). Each category gets its own icon/silhouette + a distinct
gradient background, and each individual product gets its own accent
color + label, so every single product ends up with a genuinely
different image file.

Run once (auto-run by generate_data.py) to populate assets/images/.
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

IMG_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "images")
os.makedirs(IMG_DIR, exist_ok=True)

W, H = 640, 640


def _font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def _gradient(draw_size, color_top, color_bottom):
    w, h = draw_size
    base = Image.new("RGB", (w, h), color_top)
    top = Image.new("RGB", (w, h), color_top)
    bottom = Image.new("RGB", (w, h), color_bottom)
    mask = Image.new("L", (w, h))
    mdata = []
    for y in range(h):
        mdata.extend([int(255 * (y / h))] * w)
    mask.putdata(mdata)
    base.paste(bottom, (0, 0), mask)
    return base


def _rounded_card(size, radius, fill):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=fill)
    return img


def _add_studio_realism(img: Image.Image) -> Image.Image:
    """Post-process pass that turns the flat illustration into something
    closer to a real studio product photograph: vignette, soft diagonal
    glass/glare sheen, gentle grain, and a slight overall contrast lift."""
    w, h = img.size
    img = img.convert("RGBA")

    # 1) Vignette - darken the corners like a studio softbox shot
    vignette = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse([-w * 0.35, -h * 0.35, w * 1.35, h * 1.35], fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGBA", (w, h), (0, 0, 0, 90))
    inv_vignette = Image.eval(vignette, lambda p: 255 - p)
    img = Image.composite(dark, img, inv_vignette)

    # 2) Diagonal glass/glare sheen - a soft bright diagonal band
    sheen = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(sheen)
    band_w = w * 0.35
    sd.polygon([
        (w * 0.1, 0), (w * 0.1 + band_w, 0),
        (-band_w * 0.2, h), (-band_w * 0.55, h),
    ], fill=140)
    sheen = sheen.filter(ImageFilter.GaussianBlur(45))
    light = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    img = Image.composite(light, img, sheen.point(lambda p: int(p * 0.35)))

    # 3) Subtle photographic grain for texture
    rng = random.Random(1234)
    grain = Image.new("L", (w, h))
    grain.putdata([rng.randint(-8, 8) + 128 for _ in range(w * h)])
    grain = grain.filter(ImageFilter.GaussianBlur(0.4))
    grain_rgba = Image.merge("RGBA", (grain, grain, grain, Image.new("L", (w, h), 14)))
    img = Image.alpha_composite(img, grain_rgba)

    return img


# ---- Category-specific silhouette drawers -------------------------------

def draw_smartphone(d, cx, cy, accent):
    d.rounded_rectangle([cx - 90, cy - 190, cx + 90, cy + 190], radius=40, fill=(20, 20, 24), outline=(60, 60, 66), width=4)
    d.rounded_rectangle([cx - 78, cy - 170, cx + 78, cy + 150], radius=14, fill=accent)
    d.ellipse([cx - 6, cy + 165, cx + 6, cy + 177], fill=(60, 60, 66))
    d.ellipse([cx + 55, cy - 155, cx + 65, cy - 145], fill=(10, 10, 10))


def draw_laptop(d, cx, cy, accent):
    d.rounded_rectangle([cx - 150, cy - 140, cx + 150, cy + 90], radius=16, fill=(25, 25, 30), outline=(70, 70, 78), width=4)
    d.rounded_rectangle([cx - 132, cy - 122, cx + 132, cy + 70], radius=8, fill=accent)
    d.rounded_rectangle([cx - 175, cy + 90, cx + 175, cy + 120], radius=12, fill=(40, 40, 46))


def draw_tv(d, cx, cy, accent):
    d.rounded_rectangle([cx - 180, cy - 120, cx + 180, cy + 100], radius=10, fill=(15, 15, 18), outline=(60, 60, 66), width=5)
    d.rounded_rectangle([cx - 162, cy - 102, cx + 162, cy + 82], radius=4, fill=accent)
    d.rectangle([cx - 10, cy + 100, cx + 10, cy + 140], fill=(40, 40, 46))
    d.rectangle([cx - 60, cy + 138, cx + 60, cy + 150], fill=(40, 40, 46))


def draw_tablet(d, cx, cy, accent):
    d.rounded_rectangle([cx - 110, cy - 170, cx + 110, cy + 170], radius=26, fill=(22, 22, 26), outline=(65, 65, 72), width=4)
    d.rounded_rectangle([cx - 96, cy - 152, cx + 96, cy + 140], radius=10, fill=accent)


def draw_watch(d, cx, cy, accent):
    d.rounded_rectangle([cx - 20, cy - 210, cx + 20, cy - 160], fill=(60, 60, 66))
    d.rounded_rectangle([cx - 20, cy + 160, cx + 20, cy + 210], fill=(60, 60, 66))
    d.rounded_rectangle([cx - 90, cy - 90, cx + 90, cy + 90], radius=34, fill=(20, 20, 24), outline=(70, 70, 78), width=5)
    d.ellipse([cx - 68, cy - 68, cx + 68, cy + 68], fill=accent)


def draw_console(d, cx, cy, accent):
    d.rounded_rectangle([cx - 150, cy - 60, cx + 150, cy + 60], radius=26, fill=(20, 20, 24), outline=(65, 65, 72), width=4)
    d.ellipse([cx - 110, cy - 20, cx - 70, cy + 20], fill=accent)
    d.ellipse([cx + 70, cy - 20, cx + 110, cy + 20], fill=accent)


def draw_headphones(d, cx, cy, accent):
    d.arc([cx - 110, cy - 150, cx + 110, cy + 90], start=180, end=360, fill=(40, 40, 46), width=18)
    d.rounded_rectangle([cx - 130, cy - 10, cx - 80, cy + 90], radius=24, fill=accent)
    d.rounded_rectangle([cx + 80, cy - 10, cx + 130, cy + 90], radius=24, fill=accent)


def draw_speaker(d, cx, cy, accent):
    d.rounded_rectangle([cx - 90, cy - 180, cx + 90, cy + 180], radius=36, fill=(22, 22, 26), outline=(65, 65, 72), width=4)
    d.ellipse([cx - 65, cy - 130, cx + 65, cy], fill=accent)
    d.ellipse([cx - 40, cy - 105, cx + 40, cy - 25], fill=(20, 20, 24))
    d.ellipse([cx - 45, cy + 25, cx + 45, cy + 115], fill=accent)


def draw_camera(d, cx, cy, accent):
    d.rounded_rectangle([cx - 150, cy - 90, cx + 150, cy + 90], radius=18, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    d.rounded_rectangle([cx - 40, cy - 140, cx + 60, cy - 90], fill=(25, 25, 30))
    d.ellipse([cx - 70, cy - 60, cx + 70, cy + 80], fill=(15, 15, 18))
    d.ellipse([cx - 50, cy - 40, cx + 50, cy + 60], fill=accent)


def draw_printer(d, cx, cy, accent):
    d.rounded_rectangle([cx - 160, cy - 40, cx + 160, cy + 100], radius=16, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    d.rounded_rectangle([cx - 130, cy - 90, cx + 130, cy - 40], radius=8, fill=accent)
    d.rectangle([cx - 90, cy + 100, cx + 90, cy + 130], fill=(230, 230, 230))


def draw_monitor(d, cx, cy, accent):
    d.rounded_rectangle([cx - 170, cy - 130, cx + 170, cy + 90], radius=10, fill=(20, 20, 24), outline=(65, 65, 72), width=4)
    d.rounded_rectangle([cx - 152, cy - 112, cx + 152, cy + 72], radius=4, fill=accent)
    d.rectangle([cx - 8, cy + 90, cx + 8, cy + 130], fill=(50, 50, 56))
    d.rectangle([cx - 60, cy + 128, cx + 60, cy + 142], fill=(50, 50, 56))


def draw_keyboard(d, cx, cy, accent):
    d.rounded_rectangle([cx - 180, cy - 70, cx + 180, cy + 70], radius=14, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    for r in range(3):
        for c in range(9):
            x0 = cx - 160 + c * 36
            y0 = cy - 45 + r * 32
            d.rounded_rectangle([x0, y0, x0 + 28, y0 + 24], radius=4, fill=accent)


def draw_mouse(d, cx, cy, accent):
    d.rounded_rectangle([cx - 60, cy - 130, cx + 60, cy + 130], radius=55, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    d.line([cx, cy - 130, cx, cy - 20], fill=accent, width=6)
    d.rounded_rectangle([cx - 8, cy - 130, cx + 8, cy - 60], radius=6, fill=accent)


def draw_router(d, cx, cy, accent):
    d.rounded_rectangle([cx - 160, cy - 20, cx + 160, cy + 60], radius=14, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    for i in range(3):
        x = cx - 80 + i * 80
        d.line([x, cy - 20, x - 20, cy - 150], fill=(70, 70, 78), width=6)
    for i in range(4):
        d.ellipse([cx - 130 + i * 32, cy + 10, cx - 110 + i * 32, cy + 30], fill=accent)


def draw_ssd(d, cx, cy, accent):
    d.rounded_rectangle([cx - 110, cy - 80, cx + 110, cy + 80], radius=10, fill=(30, 30, 36), outline=(70, 70, 78), width=4)
    d.rounded_rectangle([cx - 90, cy - 55, cx + 90, cy + 55], radius=6, fill=accent)


def draw_powerbank(d, cx, cy, accent):
    d.rounded_rectangle([cx - 70, cy - 170, cx + 70, cy + 170], radius=24, fill=(25, 25, 30), outline=(65, 65, 72), width=4)
    d.rounded_rectangle([cx - 50, cy - 150, cx + 50, cy + 150], radius=14, fill=accent)
    for i in range(4):
        y = cy + 100 - i * 55
        d.rounded_rectangle([cx - 30, y, cx + 30, y + 30], radius=4, fill=(255, 255, 255, 90))


def draw_smarthome(d, cx, cy, accent):
    d.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=(25, 25, 30), outline=(70, 70, 78), width=4)
    d.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], fill=accent)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(255, 255, 255, 200))


def draw_generic(d, cx, cy, accent):
    d.rounded_rectangle([cx - 130, cy - 130, cx + 130, cy + 130], radius=28, fill=(25, 25, 30), outline=(70, 70, 78), width=4)
    d.rounded_rectangle([cx - 100, cy - 100, cx + 100, cy + 100], radius=16, fill=accent)


CATEGORY_DRAWERS = {
    "Smartphones": draw_smartphone,
    "Laptops": draw_laptop,
    "Smart TVs": draw_tv,
    "Tablets": draw_tablet,
    "Smart Watches": draw_watch,
    "Gaming Consoles": draw_console,
    "Headphones": draw_headphones,
    "Speakers": draw_speaker,
    "Cameras": draw_camera,
    "Printers": draw_printer,
    "Monitors": draw_monitor,
    "Keyboards": draw_keyboard,
    "Mouse": draw_mouse,
    "Routers": draw_router,
    "SSD & Storage": draw_ssd,
    "Power Banks": draw_powerbank,
    "Smart Home": draw_smarthome,
}

CATEGORY_BG = {
    "Smartphones": ((30, 41, 59), (15, 23, 42)),
    "Laptops": ((30, 58, 95), (10, 20, 35)),
    "Smart TVs": ((20, 45, 40), (8, 18, 16)),
    "Tablets": ((45, 30, 70), (18, 12, 30)),
    "Smart Watches": ((60, 35, 20), (25, 15, 10)),
    "Gaming Consoles": ((45, 15, 55), (18, 8, 25)),
    "Headphones": ((15, 45, 55), (6, 18, 22)),
    "Speakers": ((50, 25, 25), (20, 10, 10)),
    "Cameras": ((25, 25, 25), (10, 10, 10)),
    "Printers": ((35, 40, 45), (14, 16, 18)),
    "Monitors": ((20, 30, 55), (8, 12, 22)),
    "Keyboards": ((30, 30, 40), (12, 12, 18)),
    "Mouse": ((40, 20, 40), (16, 8, 16)),
    "Routers": ((15, 40, 30), (6, 16, 12)),
    "SSD & Storage": ((35, 35, 35), (14, 14, 14)),
    "Power Banks": ((45, 40, 15), (18, 16, 6)),
    "Smart Home": ((20, 50, 50), (8, 20, 20)),
}


def _accent_from_seed(seed):
    random.seed(seed)
    h = random.random()
    # pleasant, retail-friendly accent palette (blues/greens/teals/ambers)
    palette = [
        (37, 99, 235), (16, 185, 129), (6, 182, 212), (139, 92, 246),
        (245, 158, 11), (236, 72, 153), (34, 197, 94), (59, 130, 246),
        (20, 184, 166), (244, 63, 94),
    ]
    return palette[int(h * len(palette)) % len(palette)]


def generate_product_image(product_id, category, brand, name, filename):
    bg_top, bg_bottom = CATEGORY_BG.get(category, ((30, 30, 35), (12, 12, 14)))
    img = _gradient((W, H), bg_top, bg_bottom).convert("RGBA")

    # subtle vignette / studio floor
    floor = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(floor)
    fd.ellipse([60, H - 160, W - 60, H - 40], fill=(0, 0, 0, 90))
    floor = floor.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img, floor)

    d = ImageDraw.Draw(img)
    accent = _accent_from_seed(f"{product_id}-{name}")
    drawer = CATEGORY_DRAWERS.get(category, draw_generic)
    drawer(d, W // 2, H // 2 - 20, accent)

    # brand + model label plate (bottom)
    plate = _rounded_card((W - 80, 92), 16, (0, 0, 0, 150))
    img.paste(plate, (40, H - 118), plate)
    d = ImageDraw.Draw(img)
    d.text((60, H - 105), brand.upper(), font=_font(26), fill=(255, 255, 255))
    # wrap product name if long
    short_name = name if len(name) <= 34 else name[:31] + "..."
    d.text((60, H - 68), short_name, font=_font(20), fill=(210, 220, 230))

    img = _add_studio_realism(img)
    img = img.convert("RGB")
    img.save(os.path.join(IMG_DIR, filename), format="JPEG", quality=82, optimize=True)
    return os.path.join("assets", "images", filename)


if __name__ == "__main__":
    print("This module is used by generate_data.py — run that instead.")
