"""
visual.py — Premium carousel slide generator for @matterofai.

5 design templates that rotate randomly per post:
  1. Gradient Mesh  — purple-to-blue gradient + floating particle dots
  2. Glassmorphism  — frosted glass card on gradient background
  3. Neon Glow      — dark bg with neon accent text + subtle grid
  4. Circuit Board  — dark bg with circuit-trace patterns
  5. Deep Space     — radial gradient + star dots

Typography hierarchy:
  - Slide 1 (Hook):  Extra-large (64px), centered with glow
  - Slides 2-6:      Medium (44px), clean layout
  - Slide 7 (CTA):   Branded layout

Branding: @matterofai appears top-right on slide 1, centered on slide 7,
and as a very faint watermark on slides 2-6.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import textwrap
import math
import os
import random

from config import PALETTES, CAROUSEL_W, CAROUSEL_H, FONT_BOLD, FONT_FALLBACKS
from animations import (
    draw_grid_pattern, draw_dot_grid, draw_circuit_traces,
    create_radial_gradient_frame, render_slide_badge, ParticleSystem
)

W, H = CAROUSEL_W, CAROUSEL_H


# ── Font Loading ────────────────────────────────────────────

def load_font(size: int) -> ImageFont.FreeTypeFont:
    if os.path.exists(FONT_BOLD):
        return ImageFont.truetype(FONT_BOLD, size)
    for f in FONT_FALLBACKS:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


# ── Background Generators ──────────────────────────────────

def _bg_gradient_mesh(seed: int = 0) -> Image.Image:
    """Vertical gradient with floating particle dots."""
    pal = PALETTES["gradient_mesh"]
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    
    r1, g1, b1 = pal["bg_top"]
    r2, g2, b2 = pal["bg_bottom"]
    
    for y in range(H):
        ratio = y / H
        # Add sine wave for organic feel
        wave = math.sin(ratio * math.pi * 2 + seed) * 8
        r = int(r1 + (r2 - r1) * ratio + wave)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio - wave)
        r, g, b = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    
    # Floating dots
    img_rgba = img.convert("RGBA")
    draw_dot_grid(img_rgba, spacing=70, color=(*pal["accent"], 18), radius=2)
    return img_rgba.convert("RGB")


def _bg_glassmorphism(seed: int = 0) -> Image.Image:
    """Gradient background with a frosted glass card region."""
    pal = PALETTES["glassmorphism"]
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    
    r1, g1, b1 = pal["bg_top"]
    r2, g2, b2 = pal["bg_bottom"]
    
    for y in range(H):
        ratio = y / H
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    
    # Decorative blurred circles in background
    img_rgba = img.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)
    
    rng = random.Random(seed)
    for _ in range(3):
        cx = rng.randint(100, W - 100)
        cy = rng.randint(100, H - 100)
        radius = rng.randint(120, 250)
        accent = pal["accent"] if rng.random() > 0.5 else pal["accent2"]
        ov_draw.ellipse(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=(*accent, 25)
        )
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=60))
    img_rgba = Image.alpha_composite(img_rgba, overlay)
    
    # Glass card
    card_margin = 60
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    card_draw = ImageDraw.Draw(card)
    card_draw.rounded_rectangle(
        [card_margin, 200, W - card_margin, H - 120],
        radius=30,
        fill=pal["card_bg"],
        outline=pal["card_border"],
        width=1
    )
    img_rgba = Image.alpha_composite(img_rgba, card)
    
    return img_rgba.convert("RGB")


def _bg_neon_glow(seed: int = 0) -> Image.Image:
    """Dark background with neon grid lines."""
    pal = PALETTES["neon_glow"]
    img = Image.new("RGBA", (W, H), pal["bg"])
    
    # Subtle grid
    draw_grid_pattern(img, spacing=80, color=pal["grid"])
    
    # Neon glow spots
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)
    rng = random.Random(seed)
    
    for _ in range(2):
        cx = rng.randint(200, W - 200)
        cy = rng.randint(200, H - 200)
        for r in range(150, 0, -5):
            alpha = int(3 * (150 - r) / 150)
            accent = pal["accent"] if rng.random() > 0.5 else pal["accent2"]
            ov_draw.ellipse(
                [cx - r, cy - r, cx + r, cy + r],
                fill=(*accent, alpha)
            )
    
    img = Image.alpha_composite(img, overlay)
    return img.convert("RGB")


def _bg_circuit_board(seed: int = 0) -> Image.Image:
    """Dark background with circuit trace patterns."""
    pal = PALETTES["circuit_board"]
    img = Image.new("RGBA", (W, H), pal["bg"])
    draw_circuit_traces(img, seed=seed, color=pal["trace"])
    return img.convert("RGB")


def _bg_deep_space(seed: int = 0) -> Image.Image:
    """Radial gradient with star dots."""
    import numpy as np
    pal = PALETTES["deep_space"]
    
    bg_arr = create_radial_gradient_frame(
        W, H, 
        center_color=pal["bg_center"], 
        edge_color=pal["bg_edge"]
    )
    img = Image.fromarray(bg_arr).convert("RGBA")
    
    # Star dots
    draw = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    for _ in range(60):
        x = rng.randint(0, W)
        y = rng.randint(0, H)
        size = rng.randint(1, 3)
        brightness = rng.randint(100, 255)
        draw.ellipse(
            [x - size, y - size, x + size, y + size],
            fill=(brightness, brightness, int(brightness * 0.9), rng.randint(80, 200))
        )
    
    return img.convert("RGB")


# Map of template names → generators
BG_GENERATORS = {
    "gradient_mesh": _bg_gradient_mesh,
    "glassmorphism":  _bg_glassmorphism,
    "neon_glow":      _bg_neon_glow,
    "circuit_board":  _bg_circuit_board,
    "deep_space":     _bg_deep_space,
}


# ── Accent Bar (Gradient) ──────────────────────────────────

def draw_accent_bar(draw: ImageDraw.Draw, template: str, x: int = 50, 
                     y_start: int = 80, y_end: int = None):
    """Draws a vertical gradient accent bar on the left edge."""
    if y_end is None:
        y_end = H - 80
    
    pal = PALETTES[template]
    c1 = pal["accent"]
    c2 = pal.get("accent2", pal["accent"])
    
    bar_width = 6
    for y in range(y_start, y_end):
        ratio = (y - y_start) / max(y_end - y_start, 1)
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        draw.line([(x, y), (x + bar_width, y)], fill=(r, g, b))


# ── Branding ────────────────────────────────────────────────

def draw_branding(img: Image.Image, slide_num: int, total: int, template: str):
    """
    Slide 1:  @matterofai top-right (small, accent color)
    Slide 7:  @matterofai centered (medium, part of CTA)
    Slides 2-6: Very faint diagonal watermark
    """
    pal = PALETTES[template]
    
    if slide_num == 1:
        # Top-right, small
        draw = ImageDraw.Draw(img)
        font = load_font(22)
        text = "@matterofai"
        try:
            bbox = font.getbbox(text)
            tw = bbox[2] - bbox[0]
        except Exception:
            tw = len(text) * 13
        draw.text((W - tw - 60, 50), text, fill=pal["accent"], font=font)
    
    elif slide_num == total:
        # Centered, medium — this is the CTA slide
        draw = ImageDraw.Draw(img)
        font = load_font(36)
        text = "@matterofai"
        try:
            bbox = font.getbbox(text)
            tw = bbox[2] - bbox[0]
        except Exception:
            tw = len(text) * 20
        draw.text(((W - tw) // 2, H // 2 + 100), text, fill=pal["accent"], font=font)
    
    else:
        # Faint watermark — very subtle
        watermark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        wm_draw = ImageDraw.Draw(watermark)
        font = load_font(18)
        wm_draw.text(
            (W - 180, H - 50), "@matterofai",
            fill=(*pal.get("text_dim", (136, 136, 136))[:3], 40),
            font=font
        )
        if img.mode != "RGBA":
            img_rgba = img.convert("RGBA")
            result = Image.alpha_composite(img_rgba, watermark)
            img.paste(result.convert("RGB"))
        else:
            img.paste(Image.alpha_composite(img, watermark))


# ── Slide Drawing ──────────────────────────────────────────

def draw_slide_hook(img: Image.Image, text: str, total: int, template: str):
    """Slide 1 — the hook. Extra-large, centered, with glow effect."""
    pal = PALETTES[template]
    
    # Glow layer
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    font = load_font(64)
    wrapped = textwrap.fill(text, width=16)
    
    # Measure for centering
    try:
        bbox = glow_draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=18)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except Exception:
        tw, th = W - 200, 200
    
    text_x = (W - tw) // 2
    text_y = (H - th) // 2 - 30
    
    # Glow
    glow_draw.multiline_text(
        (text_x, text_y), wrapped,
        fill=(*pal["accent"], 50),
        font=font, spacing=18, align="center"
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=25))
    
    img_rgba = img.convert("RGBA")
    img_rgba = Image.alpha_composite(img_rgba, glow)
    
    # Sharp text
    text_draw = ImageDraw.Draw(img_rgba)
    text_draw.multiline_text(
        (text_x, text_y), wrapped,
        fill=pal["text"],
        font=font, spacing=18, align="center"
    )
    
    # Slide badge
    badge = render_slide_badge(1, total)
    img_rgba.paste(badge, (60, 50), badge)
    
    # Accent bar
    draw_accent_bar(ImageDraw.Draw(img_rgba, "RGBA"), template, x=38, y_start=100, y_end=H-80)
    
    img.paste(img_rgba.convert("RGB"))


def draw_slide_body(img: Image.Image, text: str, slide_num: int, 
                     total: int, template: str):
    """Slides 2-6 — clean body text with accent bar and badge."""
    pal = PALETTES[template]
    draw = ImageDraw.Draw(img)
    
    # Accent bar
    draw_accent_bar(draw, template, x=38, y_start=80, y_end=H-80)
    
    # Slide badge
    img_rgba = img.convert("RGBA")
    badge = render_slide_badge(slide_num, total)
    img_rgba.paste(badge, (60, 50), badge)
    img.paste(img_rgba.convert("RGB"))
    draw = ImageDraw.Draw(img)
    
    # Body text
    font = load_font(44)
    wrapped = textwrap.fill(text, width=22)
    
    # Vertically centered with slight upward offset
    try:
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=14)
        th = bbox[3] - bbox[1]
    except Exception:
        th = 200
    
    text_y = (H - th) // 2 - 20
    
    draw.multiline_text(
        (90, text_y), wrapped,
        fill=pal["text"],
        font=font, spacing=14
    )


def draw_slide_cta(img: Image.Image, text: str, total: int, template: str):
    """Slide 7 — the follow CTA. Branded, centered."""
    pal = PALETTES[template]
    
    img_rgba = img.convert("RGBA")
    draw = ImageDraw.Draw(img_rgba)
    
    # Accent bar
    draw_accent_bar(draw, template, x=38, y_start=80, y_end=H-80)
    
    # Badge
    badge = render_slide_badge(total, total)
    img_rgba.paste(badge, (60, 50), badge)
    
    # CTA text — centered
    font = load_font(40)
    wrapped = textwrap.fill(text, width=24)
    
    try:
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=14)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except Exception:
        tw, th = W - 200, 160
    
    text_x = (W - tw) // 2
    text_y = (H - th) // 2 - 60
    
    draw.multiline_text(
        (text_x, text_y), wrapped,
        fill=pal["text"], font=font, spacing=14, align="center"
    )
    
    img.paste(img_rgba.convert("RGB"))


# ── Main Carousel Creator ──────────────────────────────────

def create_carousel(slides: list[str], topic: str, 
                     template: str = None) -> list[str]:
    """
    Takes slide texts, returns list of saved image paths.
    Randomly picks a design template unless one is specified.
    """
    os.makedirs("queue", exist_ok=True)
    
    # Pick template
    if template is None:
        template = random.choice(list(BG_GENERATORS.keys()))
    elif template not in BG_GENERATORS:
        template = "gradient_mesh"
    
    print(f"  🎨 Design template: {template}")
    
    bg_gen = BG_GENERATORS[template]
    paths = []
    total = len(slides)
    
    for i, text in enumerate(slides):
        slide_num = i + 1
        
        # Generate background (different seed per slide for variety)
        img = bg_gen(seed=i * 7 + hash(topic) % 100)
        
        # Draw content based on slide position
        if slide_num == 1:
            draw_slide_hook(img, text, total, template)
        elif slide_num == total:
            draw_slide_cta(img, text, total, template)
        else:
            draw_slide_body(img, text, slide_num, total, template)
        
        # Branding
        draw_branding(img, slide_num, total, template)
        
        # Save
        safe_topic = topic.lower().replace(" ", "_")[:30]
        path = f"queue/{safe_topic}_slide_{slide_num}.png"
        img.save(path, quality=95)
        paths.append(path)
        print(f"  ✅ Slide {slide_num} saved → {path}")
    
    return paths


# ── Quick test ──────────────────────────────────────────────

if __name__ == "__main__":
    test_slides = [
        "GPT doesn't know words.\nIt knows numbers.",
        "Every word you type gets converted into a vector — a list of numbers.",
        "Think of it like GPS coordinates, but for meaning.",
        "OpenAI trained GPT-4 on 1 trillion words to build this map.",
        "ChatGPT understands context through geometry, not grammar.",
        "Save this so you can explain it to someone later.",
        "Follow @matterofai — I explain AI like nobody else does."
    ]
    
    # Test all templates
    for tmpl in BG_GENERATORS:
        print(f"\n── Testing template: {tmpl} ──")
        paths = create_carousel(test_slides, f"test_{tmpl}", template=tmpl)
    
    print(f"\n🎉 All templates tested! Check the queue/ folder.")