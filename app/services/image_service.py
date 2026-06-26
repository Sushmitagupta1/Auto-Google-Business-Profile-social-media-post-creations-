import os
from datetime import date
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from app.config import settings


CREAMY_BG = (245, 240, 232)
GOLD_PRIMARY = (201, 169, 110)
GOLD_DARK = (184, 134, 11)
BEIGE_LIGHT = (237, 224, 202)
BEIGE_MEDIUM = (210, 195, 170)
DARK_TEXT = (92, 64, 51)
WHITE = (255, 255, 255)
SOFT_BLACK = (30, 30, 30)

IMAGES_DIR = Path("static/images")


def _get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    weight = "Bold" if bold else "Regular"
    candidates = [
        f"C:/Windows/Fonts/arial{'.ttf' if not bold else 'bd.ttf'}",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf".format("-Bold" if bold else ""),
        "/usr/share/fonts/truetype/liberation/LiberationSans{}-{}.ttf".format("-Bold" if bold else "", weight.replace(" ", "")),
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


LOGO_PATH = Path("static/images/upper crust-logo.png")


def enhance_image(image_path: str) -> str:
    try:
        from PIL import ImageEnhance
        img = Image.open(image_path)
        img = ImageEnhance.Contrast(img).enhance(1.15)
        img = ImageEnhance.Sharpness(img).enhance(1.2)
        img = ImageEnhance.Color(img).enhance(1.1)
        img.save(image_path, "JPEG", quality=92)
    except Exception:
        pass
    return image_path


def _composite_logo(img: Image.Image):
    if not LOGO_PATH.exists():
        return
    try:
        logo = Image.open(LOGO_PATH).convert("RGBA")
        logo_h = 60
        ratio = logo_h / logo.height
        logo_w = int(logo.width * ratio)
        logo = logo.resize((logo_w, logo_h), Image.LANCZOS)

        padding = 16
        x = img.width - logo_w - padding
        y = padding

        if logo.mode == "RGBA":
            img.paste(logo, (x, y), logo)
        else:
            img.paste(logo, (x, y))
    except Exception:
        pass


def create_special_image(
    title: str,
    outlet_name: str,
    price: Optional[float] = None,
    original_price: Optional[float] = None,
    discount_pct: Optional[int] = None,
    accent_color: str = "#D4645C",
    post_date: Optional[date] = None,
    source_image_path: Optional[str] = None,
    output_path: Optional[str] = None,
) -> str:
    W, H = settings.image_width, settings.image_height

    accent_rgb = _hex_to_rgb(accent_color)

    if source_image_path and os.path.exists(source_image_path):
        img = Image.open(source_image_path).convert("RGB")
        img = img.resize((W, H), Image.LANCZOS)
    else:
        img = Image.new("RGB", (W, H), CREAMY_BG)
        _draw_decorative_elements(img, accent_rgb)

    draw = ImageDraw.Draw(img)

    _draw_gradient_overlay(draw, W, H)

    if post_date is None:
        post_date = date.today()
    day_name = post_date.strftime("%A").upper()
    date_str = post_date.strftime("%B %d, %Y")

    y_offset = 40

    font_small = _get_font(28)
    font_medium = _get_font(36)
    font_large = _get_font(52, bold=True)
    font_xl = _get_font(72, bold=True)

    day_text = f"{day_name} SPECIAL"
    _, _, tw, th = draw.textbbox((0, 0), day_text, font=font_small)
    draw.text(((W - tw) // 2, y_offset), day_text, fill=GOLD_PRIMARY, font=font_small)
    y_offset += th + 12

    date_text = date_str
    _, _, tw, th = draw.textbbox((0, 0), date_text, font=font_small)
    draw.text(((W - tw) // 2, y_offset), date_text, fill=BEIGE_MEDIUM, font=font_small)
    y_offset += th + 30

    separator_y = y_offset
    draw.line([(W // 4, separator_y), (3 * W // 4, separator_y)], fill=accent_rgb + (180,), width=2)
    y_offset += 20

    wrapped_title = _wrap_text(title, font_large, W - 60)
    for line in wrapped_title:
        _, _, tw, th = draw.textbbox((0, 0), line, font=font_large)
        draw.text(((W - tw) // 2, y_offset), line, fill=WHITE, font=font_large)
        y_offset += th + 6

    y_offset += 10

    if price is not None:
        price_text = f"${price:.2f}"
        _, _, tw, th = draw.textbbox((0, 0), price_text, font=font_xl)
        draw.text(((W - tw) // 2, y_offset), price_text, fill=accent_rgb, font=font_xl)
        y_offset += th + 6

        if original_price and original_price > price:
            orig_text = f"was ${original_price:.2f}"
            _, _, tw, th = draw.textbbox((0, 0), orig_text, font=font_medium)
            draw.text(((W - tw) // 2, y_offset), orig_text, fill=BEIGE_MEDIUM, font=font_medium)
            y_offset += th + 6

            if discount_pct:
                save_text = f"Save {discount_pct}%"
                _, _, tw, th = draw.textbbox((0, 0), save_text, font=font_medium)
                draw.text(((W - tw) // 2, y_offset), save_text, fill=accent_rgb, font=font_medium)
                y_offset += th + 6

    y_offset = H - 60

    _, _, tw, th = draw.textbbox((0, 0), outlet_name, font=font_small)
    draw.text(((W - tw) // 2, y_offset), outlet_name, fill=GOLD_PRIMARY, font=font_small)

    if output_path is None:
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        output_path = str(IMAGES_DIR / f"post_{post_date.isoformat()}_{hash(title)}.jpg")

    _composite_logo(img)

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    img.save(output_path, "JPEG", quality=85)
    return output_path


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def _draw_decorative_elements(draw: ImageDraw.ImageDraw, accent_rgb: Tuple[int, int, int]):
    W, H = settings.image_width, settings.image_height
    for i in range(3):
        x = 30 + i * 30
        y = H - 80 + (i * 15)
        draw.ellipse([x, y, x + 8, y + 8], fill=GOLD_PRIMARY)

    for i in range(2):
        x = W - 60 - i * 30
        y = 30 + i * 25
        draw.ellipse([x, y, x + 6, y + 6], fill=accent_rgb)


def _draw_gradient_overlay(draw: ImageDraw.ImageDraw, W: int, H: int):
    for i in range(H // 2, H):
        alpha = int(180 * (i - H // 2) / (H // 2))
        draw.rectangle([0, i, W, i + 1], fill=(0, 0, 0, alpha))


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list:
    words = text.split()
    lines = []
    current_line = ""
    for word in words:
        test = f"{current_line} {word}".strip()
        bbox = font.getbbox(test)
        if bbox and bbox[2] > max_width:
            if current_line:
                lines.append(current_line)
            current_line = word
        else:
            current_line = test
    if current_line:
        lines.append(current_line)
    return lines if lines else [text]
