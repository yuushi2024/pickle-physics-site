#!/usr/bin/env python3
"""One-off asset generator for the Pickle Physics site.

Creates (all committed to the repo, never needed at build/deploy time):
  assets/img/icon-512.png, icon-192.png, icon-32.png, apple-touch-icon.png
  assets/img/favicon.ico
  assets/img/og-pickle-physics.png        (1200x630 social card)
  assets/img/thumbs/dayN.jpg              (9:16 crops of the YouTube thumbnails)

Usage:  python3 scripts/make_assets.py
Needs:  Pillow, fontTools (+ brotli)  — only for regenerating assets.
"""

from __future__ import annotations

import io
import pathlib

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "img"
THUMBS = IMG / "thumbs"
FONT_WOFF = ROOT / "assets" / "fonts" / "space-grotesk-latin.woff2"
CACHE = ROOT / ".asset-cache"

SOURCE_ICON = ROOT.parent / "downloads" / "pickle_physics_icon.png"

MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"

BG = (7, 9, 19)
CYAN = (0, 229, 255)
VIOLET = (179, 136, 255)
GOLD = (255, 214, 0)
MINT = (0, 255, 163)


def display_font(size: int, weight: int = 700):
    """Instantiate the variable Space Grotesk at a static weight for Pillow."""
    font = TTFont(FONT_WOFF)
    font.flavor = None
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": weight})
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, size)


def mono_font(size: int):
    return ImageFont.truetype(MONO, size)


def make_icons() -> None:
    src = Image.open(SOURCE_ICON).convert("RGB")
    for size, name in [
        (512, "icon-512.png"),
        (192, "icon-192.png"),
        (32, "icon-32.png"),
        (180, "apple-touch-icon.png"),
    ]:
        src.resize((size, size), Image.LANCZOS).save(IMG / name, optimize=True)
    src.resize((256, 256), Image.LANCZOS).save(
        IMG / "favicon.ico",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64)],
    )
    print("icons written")


def make_thumbs() -> None:
    for day in (1, 2, 3):
        path = THUMBS / f"day{day}.jpg"
        im = Image.open(path).convert("RGB")
        w, h = im.size
        # the vertical video frame sits in the middle of the 1280x720 thumbnail
        crop_w = int(h * 9 / 16)
        left = (w - crop_w) // 2
        im = im.crop((left, 0, left + crop_w, h)).resize((540, 960), Image.LANCZOS)
        im.save(path, quality=88, optimize=True, progressive=True)
        print(f"thumb day{day}: {im.size}")


def gradient(w: int, h: int, top, bottom) -> Image.Image:
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        grad.putpixel(
            (0, y),
            tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    return grad.resize((w, h), Image.BILINEAR)


def glow(size: tuple[int, int], center, radius, color, alpha=110) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    x, y = center
    draw.ellipse(
        (x - radius, y - radius, x + radius, y + radius),
        fill=color + (alpha,),
    )
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.55))


def gradient_text(text: str, font, colors, pad: int = 40) -> Image.Image:
    """Render text filled with a horizontal multi-stop gradient (RGBA)."""
    tmp = Image.new("L", (10, 10))
    box = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=font)
    w = box[2] - box[0] + pad * 2
    h = box[3] - box[1] + pad * 2
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((pad - box[0], pad - box[1]), text, font=font, fill=255)

    stops = colors
    grad = Image.new("RGB", (w, 1))
    for x in range(w):
        t = x / max(w - 1, 1)
        pos = t * (len(stops) - 1)
        i = min(int(pos), len(stops) - 2)
        f = pos - i
        c0, c1 = stops[i], stops[i + 1]
        grad.putpixel(
            (x, 0), tuple(round(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
        )
    grad = grad.resize((w, h), Image.BILINEAR)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out


def make_og() -> None:
    W, H = 1200, 630
    card = gradient(W, H, (10, 16, 38), (4, 5, 12)).convert("RGBA")

    # neon glows
    card.alpha_composite(glow((W, H), (140, 60), 420, CYAN, 90))
    card.alpha_composite(glow((W, H), (1080, 560), 460, VIOLET, 95))

    # grid
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 48):
        gd.line([(x, 0), (x, H)], fill=(140, 170, 255, 16))
    for y in range(0, H, 48):
        gd.line([(0, y), (W, y)], fill=(140, 170, 255, 16))
    card.alpha_composite(grid)

    # arena ring on the right
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rx, ry, rr = 930, 315, 232
    rd.ellipse((rx - rr, ry - rr, rx + rr, ry + rr), outline=CYAN + (110,), width=3)
    rd.ellipse(
        (rx - rr * 0.7, ry - rr * 0.7, rx + rr * 0.7, ry + rr * 0.7),
        outline=VIOLET + (70,),
        width=2,
    )
    card.alpha_composite(ring)

    icon = Image.open(SOURCE_ICON).convert("RGB").resize((300, 300), Image.LANCZOS)
    mask = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 300, 300), fill=255)
    card.alpha_composite(glow((W, H), (rx, ry), 210, CYAN, 60))
    card.paste(icon, (rx - 150, ry - 150), mask)

    # type
    kicker_font = mono_font(19)
    d = ImageDraw.Draw(card)
    d.text((84, 96), "OFFICIAL SITE  ·  PICKLE.TKIT.FYI", font=kicker_font, fill=(180, 196, 235))

    big = display_font(140, 700)
    line1 = Image.new("RGBA", (1, 1))
    t1 = "PICKLE"
    bbox = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), t1, font=big)
    card.alpha_composite(gradient_text(t1, big, [(255, 255, 255), (200, 230, 255)]), (78, 140))
    del line1, bbox

    t2 = gradient_text("PHYSICS", big, [CYAN, (122, 212, 255), VIOLET])
    card.alpha_composite(t2, (78, 250))

    sub_font = display_font(28, 500)
    d.text(
        (86, 414),
        "Usually daily physics simulation battles.",
        font=sub_font,
        fill=(205, 216, 242),
    )
    d.text(
        (86, 452),
        "18:00 JST · skips reported next day",
        font=sub_font,
        fill=(205, 216, 242),
    )

    # champion chip (drawn on its own layer so the alpha actually blends)
    chip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chip)
    chip_font = mono_font(20)
    label = "CHAMPION · MINT    5 MATCHES"
    chip_w = cd.textlength(label, font=chip_font)
    cd.rounded_rectangle(
        (84, 506, 84 + chip_w + 44, 560),
        radius=27,
        fill=(179, 136, 255, 46),
        outline=VIOLET + (170,),
        width=2,
    )
    cd.text((106, 521), label, font=chip_font, fill=(228, 216, 255))
    card.alpha_composite(chip)

    card.convert("RGB").save(IMG / "og-pickle-physics.png", optimize=True)
    print("og image written 1200x630")


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    make_icons()
    make_thumbs()
    make_og()


if __name__ == "__main__":
    main()
