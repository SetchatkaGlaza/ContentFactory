"""Обложки 1200×630 (подходят для сайта, Telegram, ВК и Дзена).

Три стиля:
  photo — фото из библиотеки бренда + затемнение + заголовок;
  paper — типографская обложка на «бумажном» фоне с фото-окном;
  color — заливка цветом рубрики, крупный заголовок.
Фото подбирается по тегам темы. При заданном IMAGE_API_KEY фото можно генерировать
нейросетью (OpenAI-совместимый /images/generations), иначе берётся библиотека бренда.
"""
from __future__ import annotations

import base64
import hashlib
import os
import time
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import db, textkit as tk
from .seed_data import STOCK

APP = Path(__file__).resolve().parent
FONTS = APP.parent / "web" / "fonts"
STOCK_DIR = APP / "stock"
W, H = 1200, 630
IMAGE_KEY = os.getenv("IMAGE_API_KEY", "").strip()
IMAGE_URL = os.getenv("IMAGE_BASE_URL", "https://api.openai.com/v1").rstrip("/")
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "gpt-image-1")
FOCUS: dict[str, float] = {}  # горизонтальная точка интереса (0..1)


def font(name: str, size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONTS / name), size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def pick_stock(text: str) -> str:
    ws = set(tk.words(text))
    best, score = "stock_beans.jpg", -1
    for fname, tags in STOCK.items():
        s = sum(1 for t in tags.split() if any(w.startswith(t[:5]) for w in ws))
        if s > score:
            best, score = fname, s
    return best


def cover_fill(img: Image.Image, w: int, h: int, focus: float = 0.5) -> Image.Image:
    r = max(w / img.width, h / img.height)
    im = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    x = int((im.width - w) * focus)
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def wrap(draw: ImageDraw.ImageDraw, text: str, f, max_w: int, max_lines: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(",.:;") + "…"
    return lines


def fit_title(draw, text, max_w, max_h, sizes=(62, 56, 50, 44, 40), lines=4):
    for s in sizes:
        f = font("Lora.ttf", s, "SemiBold")
        ls = wrap(draw, text, f, max_w, lines)
        if len(ls) * s * 1.18 <= max_h and not ls[-1].endswith("…"):
            return f, ls, s
    f = font("Lora.ttf", sizes[-1], "SemiBold")
    return f, wrap(draw, text, f, max_w, lines), sizes[-1]


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ai_photo(prompt: str) -> Image.Image | None:
    if not IMAGE_KEY:
        return None
    try:
        r = httpx.post(f"{IMAGE_URL}/images/generations", timeout=120, headers={"Authorization": f"Bearer {IMAGE_KEY}"},
                       json={"model": IMAGE_MODEL, "prompt": prompt, "size": "1536x1024", "n": 1})
        r.raise_for_status()
        d = r.json()["data"][0]
        raw = base64.b64decode(d["b64_json"]) if d.get("b64_json") else httpx.get(d["url"], timeout=60).content
        from io import BytesIO
        return Image.open(BytesIO(raw)).convert("RGB")
    except Exception:
        return None


def render(item: dict, rubric: dict, brand: dict, style: str = "photo", photo: str | None = None) -> str:
    """Нарисовать обложку, вернуть имя файла в MEDIA_DIR."""
    title = item["title"]
    color = hex_rgb(rubric.get("color", "#2f6b4f"))
    stock_name = photo or pick_stock(f"{title} {item.get('keywords', '')} {rubric.get('name', '')}")
    src = None
    if style == "ai":
        src = ai_photo(f"Editorial photo for an article '{title}', warm natural light, no text")
        style = "photo"
    if src is None:
        src = Image.open(STOCK_DIR / stock_name).convert("RGB")
    focus = FOCUS.get(stock_name, 0.5)
    brand_name = brand.get("name", "")
    small = font("Onest.ttf", 22, "Medium")
    chip_f = font("Onest.ttf", 20, "SemiBold")

    if style == "photo":
        img = cover_fill(src, W, H, focus)
        shade = Image.new("L", (W, H))
        sd = ImageDraw.Draw(shade)
        for y in range(H):
            bottom = 40 + 175 * max(0, (y - 120) / (H - 120)) ** 1.3
            top = 40 + 90 * max(0, 1 - y / 120)
            sd.line([(0, y), (W, y)], fill=int(max(bottom, top)))
        img = Image.composite(Image.new("RGB", (W, H), (22, 16, 10)), img, shade)
        d = ImageDraw.Draw(img)
        f, lines, s = fit_title(d, title, W - 140, 260)
        y = H - 70 - len(lines) * s * 1.18
        cw = d.textlength(rubric["name"].upper(), font=chip_f) + 32
        d.rounded_rectangle([70, y - 58, 70 + cw, y - 20], radius=19, fill=color)
        d.text((86, y - 39), rubric["name"].upper(), font=chip_f, fill="white", anchor="lm")
        for i, ln in enumerate(lines):
            d.text((70, y + i * s * 1.18), ln, font=f, fill=(255, 250, 240))
        d.text((W - 70, 58), brand_name, font=small, fill=(255, 250, 240), anchor="rm")
    elif style == "paper":
        img = Image.new("RGB", (W, H), (246, 240, 228))
        d = ImageDraw.Draw(img)
        ph = cover_fill(src, 470, 510, focus)
        mask = Image.new("L", ph.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, *ph.size], radius=26, fill=255)
        img.paste(ph, (W - 470 - 60, 60), mask)
        d.rectangle([60, 60, 66, 160], fill=color)
        d.text((86, 74), rubric["name"].upper(), font=chip_f, fill=color)
        d.text((86, 112), brand_name, font=small, fill=(120, 104, 86))
        f, lines, s = fit_title(d, title, 540, 330, sizes=(56, 50, 46, 42, 38), lines=5)
        y = 210 + (330 - len(lines) * s * 1.18) / 2
        for i, ln in enumerate(lines):
            d.text((60, y + i * s * 1.18), ln, font=f, fill=(34, 28, 22))
        d.line([(60, H - 80), (600, H - 80)], fill=(220, 208, 188), width=2)
        d.text((60, H - 56), brand.get("site", "").replace("https://", ""), font=small, fill=(120, 104, 86), anchor="lm")
    else:  # color
        img = Image.new("RGB", (W, H), color)
        ph = cover_fill(src, W, H, focus).filter(ImageFilter.GaussianBlur(2))
        img = Image.blend(img, ph, 0.18)
        d = ImageDraw.Draw(img)
        d.text((70, 70), rubric["name"].upper(), font=chip_f, fill=(255, 250, 240))
        f, lines, s = fit_title(d, title, W - 160, 360, sizes=(72, 64, 58, 52, 46))
        y = (H - len(lines) * s * 1.18) / 2 + 10
        for i, ln in enumerate(lines):
            d.text((70, y + i * s * 1.18), ln, font=f, fill="white")
        d.text((70, H - 66), brand_name, font=small, fill=(255, 250, 240), anchor="lm")

    db.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    tag = hashlib.md5(f"{item['id']}{title}{style}{stock_name}{time.time()}".encode()).hexdigest()[:8]
    name = f"cover_{item['id']}_{tag}.jpg"
    for old in db.MEDIA_DIR.glob(f"cover_{item['id']}_*.jpg"):
        old.unlink()
    img.save(db.MEDIA_DIR / name, quality=88)
    return name


def stock_list() -> list[str]:
    return sorted(STOCK)
