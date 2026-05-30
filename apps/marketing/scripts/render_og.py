"""Render OG-Default-Image für QPR-2026 (1200x630).

Marken-Petrol-Hintergrund + Wortmarke + Subline + Ampel-Mark.
"""
from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1200, 630
PETROL_900 = (14, 58, 79)      # tiefes Petrol (Background-Top)
PETROL_700 = (26, 82, 118)     # Marken-Petrol (Background-Bottom)
WHITE = (255, 255, 255)
NEUTRAL_200 = (203, 213, 225)
AMPEL_A = (34, 139, 80)        # grün
AMPEL_B = (240, 180, 40)       # gelb
AMPEL_D = (200, 60, 60)        # rot


def vertical_gradient(size, top, bottom):
    img = Image.new("RGB", size, top)
    draw = ImageDraw.Draw(img)
    w, h = size
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] * (1 - t) + bottom[0] * t)
        g = int(top[1] * (1 - t) + bottom[1] * t)
        b = int(top[2] * (1 - t) + bottom[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def find_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def main():
    out_png = "/tmp/p3-mktseo/apps/marketing/public/og/og-default.png"
    out_jpg = "/tmp/p3-mktseo/apps/marketing/public/og/og-default.jpg"

    bg = vertical_gradient((W, H), PETROL_900, PETROL_700)
    draw = ImageDraw.Draw(bg)

    # Dezente Ecken-Akzente
    draw.rectangle([(0, 0), (W, 6)], fill=AMPEL_A)
    draw.rectangle([(0, H - 6), (W, H)], fill=AMPEL_A)

    # Fonts (System-Fallbacks für macOS / Linux)
    bold_fonts = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/SFNS.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    regular_fonts = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]

    f_label = find_font(bold_fonts, 28)
    f_title = find_font(bold_fonts, 120)
    f_sub = find_font(regular_fonts, 38)
    f_meta = find_font(regular_fonts, 26)

    # Eyebrow / Label
    label_text = "READINESS-CHECK"
    draw.text((80, 90), label_text, font=f_label, fill=NEUTRAL_200)

    # Wortmarke
    title_text = "QPR-2026"
    draw.text((76, 140), title_text, font=f_title, fill=WHITE)

    # Petrol-Akzent unter Wortmarke
    draw.rectangle([(80, 290), (200, 296)], fill=AMPEL_A)

    # Subline (zweizeilig falls nötig)
    sub_line1 = "Readiness-Check für die"
    sub_line2 = "MD-Qualitätsprüfung ab 1. Juli 2026"
    draw.text((80, 330), sub_line1, font=f_sub, fill=NEUTRAL_200)
    draw.text((80, 380), sub_line2, font=f_sub, fill=WHITE)

    # Ampel-Mark rechts unten (3 Kreise: grün/gelb/rot)
    cy = H - 110
    radius = 28
    gap = 30
    start_x = W - 80 - (3 * 2 * radius + 2 * gap)
    for i, color in enumerate([AMPEL_A, AMPEL_B, AMPEL_D]):
        cx = start_x + i * (2 * radius + gap) + radius
        draw.ellipse(
            [(cx - radius, cy - radius), (cx + radius, cy + radius)],
            fill=color,
            outline=WHITE,
            width=3,
        )

    # Footer-Meta
    meta_text = "qpr.froehlichdienste.de  ·  Fröhlich Dienste"
    draw.text((80, H - 70), meta_text, font=f_meta, fill=NEUTRAL_200)

    bg.save(out_png, "PNG", optimize=True)
    bg.convert("RGB").save(out_jpg, "JPEG", quality=88, optimize=True, progressive=True)
    print(f"wrote {out_png}")
    print(f"wrote {out_jpg}")


if __name__ == "__main__":
    main()
