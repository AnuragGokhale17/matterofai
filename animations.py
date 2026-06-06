"""
animations.py — Reusable animation building blocks for reels.

Uses PIL to generate frames and moviepy to compose them into clips.
Produces 3Blue1Brown-inspired visuals: smooth reveals, glowing elements,
animated node graphs, gradient shifts, particle systems.

CONTENT-AWARE OVERLAYS:
Each draw_*_overlay function renders a themed mini-illustration that
matches the *meaning* of the slide text, not a random graph.

All functions return moviepy VideoClip objects ready for compositing.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import math
import os
import textwrap

# ── Constants ────────────────────────────────────────────────

REEL_W, REEL_H = 1080, 1920
FPS = 30

# Color palette
COLORS = {
    "bg_dark":    (13, 13, 13),
    "bg_deep":    (8, 8, 24),
    "accent":     (108, 99, 255),    # purple
    "accent2":    (0, 210, 255),     # cyan
    "accent3":    (255, 107, 107),   # coral
    "text":       (245, 245, 245),
    "text_dim":   (136, 136, 136),
    "glow":       (108, 99, 255, 80),
    "node_on":    (108, 99, 255),
    "node_off":   (50, 50, 70),
    "edge":       (60, 60, 90),
}

FONT_PATH = "assets/fonts/Inter-Bold.otf"


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    if os.path.exists(FONT_PATH):
        return ImageFont.truetype(FONT_PATH, size)
    macos_fonts = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for f in macos_fonts:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


# ── Gradient Backgrounds ────────────────────────────────────

def create_gradient_frame(w: int, h: int, 
                          color_top: tuple, color_bottom: tuple,
                          t: float = 0, shift_speed: float = 0.1) -> np.ndarray:
    """
    Creates a vertical gradient that subtly shifts hue over time.
    Returns numpy array (H, W, 3) uint8.
    """
    # Apply time-based hue shift
    shift = int(20 * math.sin(2 * math.pi * shift_speed * t))
    
    r1, g1, b1 = color_top
    r2, g2, b2 = color_bottom
    
    # Shift the accent channel
    r1 = max(0, min(255, r1 + shift))
    g2 = max(0, min(255, g2 + shift // 2))
    
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        ratio = y / h
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        arr[y, :] = [r, g, b]
    
    return arr


def create_radial_gradient_frame(w: int, h: int,
                                  center_color: tuple = (30, 20, 80),
                                  edge_color: tuple = (8, 8, 16)) -> np.ndarray:
    """Radial gradient from center outward."""
    cx, cy = w // 2, h // 2
    max_dist = math.sqrt(cx**2 + cy**2)
    
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    dist = np.sqrt((x_coords - cx)**2 + (y_coords - cy)**2) / max_dist
    dist = np.clip(dist, 0, 1)
    
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = (center_color[c] + (edge_color[c] - center_color[c]) * dist).astype(np.uint8)
    
    return arr


# ── Particle System ─────────────────────────────────────────

class ParticleSystem:
    """Floating dots that drift slowly — gives a cinematic feel."""
    
    def __init__(self, count: int = 15, w: int = REEL_W, h: int = REEL_H):
        self.w = w
        self.h = h
        np.random.seed(42)
        self.x = np.random.uniform(0, w, count).astype(float)
        self.y = np.random.uniform(0, h, count).astype(float)
        self.vx = np.random.uniform(-0.15, 0.15, count)
        self.vy = np.random.uniform(-0.25, -0.05, count)  # slower upward drift
        self.sizes = np.random.randint(2, 4, count)
        self.alphas = np.random.uniform(0.1, 0.35, count)
    
    def draw_on(self, img: Image.Image, t: float):
        """Draw particles at time t onto a PIL Image."""
        draw = ImageDraw.Draw(img, "RGBA")
        for i in range(len(self.x)):
            px = (self.x[i] + self.vx[i] * t * 60) % self.w
            py = (self.y[i] + self.vy[i] * t * 60) % self.h
            s = self.sizes[i]
            # Pulsing alpha
            alpha = int(255 * self.alphas[i] * (0.5 + 0.5 * math.sin(t * 2 + i)))
            color = (108, 99, 255, max(20, alpha))
            draw.ellipse([px - s, py - s, px + s, py + s], fill=color)


# ── Text Reveal Animation ──────────────────────────────────

def render_text_reveal_frame(text: str, t: float, duration: float,
                              w: int = REEL_W, h: int = REEL_H,
                              font_size: int = 68,
                              bg_array: np.ndarray = None) -> np.ndarray:
    """
    Renders a frame where text appears word-by-word with a glow effect.
    t: current time in seconds
    duration: total reveal duration
    Returns numpy array (H, W, 3).
    """
    if bg_array is not None:
        img = Image.fromarray(bg_array)
    else:
        img = Image.new("RGB", (w, h), COLORS["bg_dark"])
    
    draw = ImageDraw.Draw(img, "RGBA")
    font = _load_font(font_size)
    
    # Split text into words
    words = text.split()
    total_words = len(words)
    if total_words == 0:
        return np.array(img)
    
    # How many words should be visible at time t
    reveal_duration = duration * 0.7  # reveal takes 70% of time, rest holds
    progress = min(t / max(reveal_duration, 0.01), 1.0)
    visible_count = int(progress * total_words) + (1 if progress > 0 else 0)
    visible_count = min(visible_count, total_words)
    
    # Wrap the full text
    wrapped = textwrap.fill(text, width=26)
    wrapped_words = wrapped.split()
    
    # Build the visible text
    visible_text = " ".join(words[:visible_count])
    visible_wrapped = textwrap.fill(visible_text, width=26)
    
    # Text position — vertically centered
    text_y = h // 3
    text_x = 120
    
    # Draw glow behind the latest word
    if visible_count > 0 and visible_count <= total_words:
        # Glow layer
        glow_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_img)
        glow_draw.multiline_text(
            (text_x, text_y), visible_wrapped,
            fill=(108, 99, 255, 40),
            font=font, spacing=20
        )
        glow_img = glow_img.filter(ImageFilter.GaussianBlur(radius=15))
        img.paste(Image.alpha_composite(
            img.convert("RGBA"), glow_img
        ).convert("RGB"))
        draw = ImageDraw.Draw(img, "RGBA")
    
    # Draw the visible text with drop shadow
    if visible_wrapped:
        # Subtle, clean drop shadow for legibility
        draw.multiline_text(
            (text_x + 3, text_y + 3), visible_wrapped,
            fill=(0, 0, 0, 200), font=font, spacing=20
        )
        draw.multiline_text(
            (text_x, text_y), visible_wrapped,
            fill=COLORS["text"], font=font, spacing=20
        )
    
    # Blinking cursor after last word
    if progress < 1.0 and int(t * 3) % 2 == 0:
        # Approximate cursor position
        lines = visible_wrapped.split("\n") if visible_wrapped else [""]
        last_line = lines[-1] if lines else ""
        try:
            bbox = font.getbbox(last_line)
            cursor_x = text_x + bbox[2] + 8
        except Exception:
            cursor_x = text_x + len(last_line) * 30
        cursor_y = text_y + (len(lines) - 1) * (font_size + 20)
        draw.rectangle(
            [cursor_x, cursor_y, cursor_x + 3, cursor_y + font_size],
            fill=COLORS["accent"]
        )
    
    return np.array(img)


# ── Progress Bar ────────────────────────────────────────────

def render_progress_bar(current: int, total: int,
                         w: int = REEL_W, bar_height: int = 4) -> Image.Image:
    """
    Returns a thin progress bar image (w × bar_height) showing slide position.
    Uses gradient fill from purple to cyan.
    """
    img = Image.new("RGBA", (w, bar_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    filled_w = int((current / total) * w)
    
    # Gradient fill
    for x in range(filled_w):
        ratio = x / max(filled_w, 1)
        r = int(108 + (0 - 108) * ratio)
        g = int(99 + (210 - 99) * ratio)
        b = int(255)
        draw.line([(x, 0), (x, bar_height - 1)], fill=(r, g, b, 220))
    
    return img


# ── Slide Counter Badge ─────────────────────────────────────

def render_slide_badge(current: int, total: int) -> Image.Image:
    """Renders a modern pill-shaped slide counter badge."""
    font = _load_font(24)
    text = f"{current}/{total}"
    
    # Measure text
    try:
        bbox = font.getbbox(text)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except Exception:
        tw, th = len(text) * 14, 24
    
    padding_x, padding_y = 20, 10
    pill_w = tw + padding_x * 2
    pill_h = th + padding_y * 2
    
    img = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Pill background
    radius = pill_h // 2
    draw.rounded_rectangle(
        [0, 0, pill_w - 1, pill_h - 1],
        radius=radius,
        fill=(108, 99, 255, 50),
        outline=(108, 99, 255, 120),
        width=1
    )
    
    # Text centered
    draw.text(
        (padding_x, padding_y - 2), text,
        fill=(200, 200, 255, 220), font=font
    )
    
    return img


# ── Glow Text Renderer ─────────────────────────────────────

def render_glow_text(text: str, font_size: int = 64,
                      text_color: tuple = None,
                      glow_color: tuple = None,
                      max_width: int = 20) -> Image.Image:
    """
    Renders text with a soft glow behind it.
    Returns RGBA Image just large enough to contain the text + glow.
    """
    if text_color is None:
        text_color = COLORS["text"]
    if glow_color is None:
        glow_color = COLORS["accent"]
    
    font = _load_font(font_size)
    wrapped = textwrap.fill(text, width=max_width)
    
    # Measure
    temp_img = Image.new("RGBA", (1, 1))
    temp_draw = ImageDraw.Draw(temp_img)
    try:
        bbox = temp_draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=16)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    except Exception:
        tw, th = len(text) * 30, font_size * (wrapped.count("\n") + 1)
    
    padding = 60  # extra space for glow
    w, h = tw + padding * 2, th + padding * 2
    
    # Glow layer
    glow_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img)
    glow_draw.multiline_text(
        (padding, padding), wrapped,
        fill=(*glow_color, 60), font=font, spacing=16
    )
    glow_img = glow_img.filter(ImageFilter.GaussianBlur(radius=20))
    
    # Text layer
    text_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_img)
    text_draw.multiline_text(
        (padding, padding), wrapped,
        fill=(*text_color, 255) if len(text_color) == 3 else text_color,
        font=font, spacing=16
    )
    
    # Composite
    result = Image.alpha_composite(glow_img, text_img)
    return result


# ── Grid Pattern Background ────────────────────────────────

def draw_grid_pattern(img: Image.Image, spacing: int = 60, 
                       color: tuple = (30, 30, 50, 40)):
    """Draws a subtle grid pattern on the image."""
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    
    for x in range(0, w, spacing):
        draw.line([(x, 0), (x, h)], fill=color, width=1)
    for y in range(0, h, spacing):
        draw.line([(0, y), (w, y)], fill=color, width=1)


def draw_dot_grid(img: Image.Image, spacing: int = 50,
                   color: tuple = (108, 99, 255, 30), radius: int = 2):
    """Draws a subtle dot grid pattern on the image."""
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    
    for x in range(spacing, w, spacing):
        for y in range(spacing, h, spacing):
            draw.ellipse(
                [x - radius, y - radius, x + radius, y + radius],
                fill=color
            )


# ── Circuit Trace Pattern ──────────────────────────────────

def draw_circuit_traces(img: Image.Image, seed: int = 42,
                         color: tuple = (108, 99, 255, 25)):
    """Draws subtle circuit-board-like trace patterns."""
    import random
    rng = random.Random(seed)
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    
    for _ in range(15):
        x = rng.randint(0, w)
        y = rng.randint(0, h)
        
        for _ in range(rng.randint(3, 8)):
            direction = rng.choice(["h", "v"])
            length = rng.randint(40, 200)
            
            if direction == "h":
                x2 = min(w, x + length)
                draw.line([(x, y), (x2, y)], fill=color, width=1)
                # Node at junction
                draw.ellipse([x2 - 3, y - 3, x2 + 3, y + 3], fill=color)
                x = x2
            else:
                y2 = min(h, y + length)
                draw.line([(x, y), (x, y2)], fill=color, width=1)
                draw.ellipse([x - 3, y2 - 3, x + 3, y2 + 3], fill=color)
                y = y2


# ════════════════════════════════════════════════════════════
#  CONTENT-AWARE OVERLAY SYSTEM
#
#  Each overlay is a themed mini-illustration that visually
#  matches the MEANING of the slide text.
#
#  Mapping logic lives in reel_maker.py (ANIMATION_MAP).
# ════════════════════════════════════════════════════════════

# ── Helper: bezier curve ───────────────────────────────────

def _bezier_quad(p0, p1, p2, steps=30):
    """Returns a list of (x,y) integer points on a quadratic bezier."""
    pts = []
    for i in range(steps + 1):
        s = i / steps
        x = (1 - s)**2 * p0[0] + 2*(1 - s)*s * p1[0] + s**2 * p2[0]
        y = (1 - s)**2 * p0[1] + 2*(1 - s)*s * p1[1] + s**2 * p2[1]
        pts.append((int(x), int(y)))
    return pts


def _draw_arrow(draw, x1, y1, x2, y2, color, width=2, head_size=10):
    """Draws a line with an arrowhead."""
    draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
    angle = math.atan2(y2 - y1, x2 - x1)
    lx = x2 - head_size * math.cos(angle - 0.4)
    ly = y2 - head_size * math.sin(angle - 0.4)
    rx = x2 - head_size * math.cos(angle + 0.4)
    ry = y2 - head_size * math.sin(angle + 0.4)
    draw.polygon([(x2, y2), (int(lx), int(ly)), (int(rx), int(ry))], fill=color)


# ── 1. NEURAL NETWORK ──────────────────────────────────────
# Use when: neural, network, neuron, layer, deep learning, parameter, weight, model

def draw_neural_net_overlay(bg_img: Image.Image, t: float, duration: float,
                            box: tuple):
    """Draws an animated neural network with nodes lighting up layer-by-layer."""
    layers = [4, 6, 6, 3]
    draw = ImageDraw.Draw(bg_img, "RGBA")
    
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    n_layers = len(layers)
    layer_spacing = bw / (n_layers - 1) if n_layers > 1 else bw / 2
    node_radius = 12
    
    positions = []
    layer_indices = []
    
    for li, count in enumerate(layers):
        x = x1 + li * layer_spacing
        total_height = (count - 1) * 50
        start_y = y1 + (bh // 2) - total_height // 2
        for ni in range(count):
            y = start_y + ni * 50
            positions.append((int(x), int(y)))
            layer_indices.append(li)
            
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    active_layer = progress * (n_layers - 1)
    
    # Edges
    for li in range(n_layers - 1):
        count_a = layers[li]
        count_b = layers[li + 1]
        start_a = sum(layers[:li])
        start_b = sum(layers[:li + 1])
        
        for ai in range(count_a):
            for bi in range(count_b):
                pa = positions[start_a + ai]
                pb = positions[start_b + bi]
                edge_active = active_layer >= li
                if edge_active:
                    intensity = max(0, 1.0 - abs(active_layer - li - 0.5) * 0.5)
                    alpha = int(40 + 120 * intensity)
                    color = (108, 99, 255, alpha)
                else:
                    color = (60, 60, 90, 40)
                draw.line([pa, pb], fill=color, width=1)
                
    # Nodes
    for i, (x, y) in enumerate(positions):
        li = layer_indices[i]
        if li <= active_layer:
            intensity = max(0, 1.0 - abs(active_layer - li) * 0.3)
            r, g, b = 108, 99, 255
            glow_r = node_radius + 6
            draw.ellipse([x - glow_r, y - glow_r, x + glow_r, y + glow_r],
                         fill=(r, g, b, int(50 * intensity)))
            draw.ellipse([x - node_radius, y - node_radius, x + node_radius, y + node_radius],
                         fill=(r, g, b, 255), outline=(200, 200, 255, 200), width=2)
        else:
            draw.ellipse([x - node_radius, y - node_radius, x + node_radius, y + node_radius],
                         fill=(50, 50, 70, 180), outline=(80, 80, 100, 100), width=1)


# ── 2. VECTOR / EMBEDDING SPACE ────────────────────────────
# Use when: vector, embedding, dimension, coordinate, space, meaning, represent

def draw_vector_space_overlay(bg_img: Image.Image, t: float, duration: float,
                              box: tuple):
    """Draws labeled dots in a 2D embedding space with arrows showing relationships."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Axes
    axis_color = (108, 99, 255, 60)
    draw.line([(x1 + 20, cy), (x2 - 20, cy)], fill=axis_color, width=1)
    draw.line([(cx, y1 + 20), (cx, y2 - 20)], fill=axis_color, width=1)
    
    # Labeled word dots that appear one by one
    words = [
        ("king", -80, -60, (255, 107, 107)),
        ("queen", -60, -90, (255, 107, 107)),
        ("man", -130, 30, (0, 210, 255)),
        ("woman", -110, 0, (0, 210, 255)),
        ("cat", 100, 70, (108, 255, 140)),
        ("dog", 130, 50, (108, 255, 140)),
    ]
    font = _load_font(22)
    
    for i, (label, dx, dy, col) in enumerate(words):
        appear_time = (i / len(words)) * 0.6
        if progress < appear_time:
            continue
        
        fade = min((progress - appear_time) / 0.15, 1.0)
        px = cx + dx
        py = cy + dy
        r = int(8 * fade)
        alpha = int(255 * fade)
        
        # Glow
        gr = r + 6
        draw.ellipse([px - gr, py - gr, px + gr, py + gr], fill=(*col, int(40 * fade)))
        # Dot
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(*col, alpha))
        # Label
        draw.text((px + 12, py - 10), label, fill=(*col, alpha), font=font)
    
    # Relationship arrow: king - man + woman ≈ queen
    if progress > 0.7:
        arrow_alpha = int(200 * min((progress - 0.7) / 0.2, 1.0))
        arrow_col = (255, 210, 0, arrow_alpha)
        # man → king
        _draw_arrow(draw, cx - 130, cy + 30, cx - 80, cy - 60, arrow_col, width=2, head_size=8)
        # woman → queen
        _draw_arrow(draw, cx - 110, cy, cx - 60, cy - 90, arrow_col, width=2, head_size=8)


# ── 3. DATA FLOW / PIPELINE ────────────────────────────────
# Use when: convert, process, step, pipeline, transform, input, output, send, query

def draw_data_flow_overlay(bg_img: Image.Image, t: float, duration: float,
                           box: tuple):
    """Draws boxes connected by arrows showing a data pipeline."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    font = _load_font(20)
    
    steps = ["Input", "Tokenize", "Embed", "Transform", "Output"]
    n = len(steps)
    box_w = int(bw * 0.15)
    box_h = 44
    gap = (bw - n * box_w) / (n + 1)
    
    for i, label in enumerate(steps):
        appear_time = (i / n) * 0.7
        if progress < appear_time:
            continue
        
        fade = min((progress - appear_time) / 0.15, 1.0)
        alpha = int(220 * fade)
        
        bx = int(x1 + gap * (i + 1) + box_w * i)
        by = y1 + bh // 2 - box_h // 2
        
        # Box
        draw.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=8,
                               fill=(108, 99, 255, int(40 * fade)),
                               outline=(108, 99, 255, alpha), width=2)
        # Label
        try:
            lbbox = font.getbbox(label)
            tw = lbbox[2] - lbbox[0]
        except Exception:
            tw = len(label) * 11
        draw.text((bx + (box_w - tw) // 2, by + 12), label,
                  fill=(245, 245, 245, alpha), font=font)
        
        # Arrow to next box
        if i < n - 1:
            next_appear = ((i + 1) / n) * 0.7
            if progress > next_appear:
                arrow_fade = min((progress - next_appear) / 0.1, 1.0)
                ax1 = bx + box_w + 4
                ax2 = int(x1 + gap * (i + 2) + box_w * (i + 1)) - 4
                ay = by + box_h // 2
                _draw_arrow(draw, ax1, ay, ax2, ay,
                            (0, 210, 255, int(200 * arrow_fade)), width=2, head_size=8)
    
    # Animated data pulse traveling through pipeline
    if progress > 0.15:
        pulse_pos = ((progress - 0.15) / 0.85)
        px = int(x1 + pulse_pos * bw)
        py = y1 + bh // 2
        pulse_r = 5
        draw.ellipse([px - pulse_r, py - pulse_r, px + pulse_r, py + pulse_r],
                     fill=(0, 210, 255, 200))
        draw.ellipse([px - pulse_r - 8, py - pulse_r - 8, px + pulse_r + 8, py + pulse_r + 8],
                     fill=(0, 210, 255, 40))


# ── 4. BINARY / ENCODING ───────────────────────────────────
# Use when: number, binary, code, digit, encode, token, tokenize, 0 and 1

def draw_binary_overlay(bg_img: Image.Image, t: float, duration: float,
                        box: tuple):
    """Draws cascading binary numbers that morph into readable text."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    import random
    rng = random.Random(42)
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    font = _load_font(20)
    font_sm = _load_font(16)
    
    # Raining binary columns
    cols = 20
    col_w = bw // cols
    for c in range(cols):
        x = x1 + c * col_w + col_w // 2
        speed = rng.uniform(0.8, 1.5)
        offset = rng.random() * 200
        
        for row in range(8):
            char_y = y1 + int((offset + t * speed * 100 + row * 28) % bh)
            digit = rng.choice(["0", "1"])
            dist_from_bottom = (y2 - char_y) / bh
            alpha = int(180 * max(0, 1.0 - dist_from_bottom * 2) * progress)
            color = (0, 210, 255, max(10, alpha))
            draw.text((x, char_y), digit, fill=color, font=font_sm)
    
    # Central "translation" label once fully revealed
    if progress > 0.6:
        label_alpha = int(255 * min((progress - 0.6) / 0.2, 1.0))
        label = '"Hello" → [0.82, -0.31, 1.07 …]'
        try:
            lbbox = font.getbbox(label)
            tw = lbbox[2] - lbbox[0]
        except Exception:
            tw = len(label) * 12
        lx = x1 + (bw - tw) // 2
        ly = y1 + bh // 2 - 16
        # Background pill
        draw.rounded_rectangle([lx - 16, ly - 8, lx + tw + 16, ly + 36], radius=12,
                               fill=(8, 8, 24, int(200 * label_alpha / 255)),
                               outline=(108, 99, 255, label_alpha), width=2)
        draw.text((lx, ly), label, fill=(245, 245, 245, label_alpha), font=font)


# ── 5. COMPARISON BARS ─────────────────────────────────────
# Use when: compare, versus, vs, better, worse, more, less, x times, 10x

def draw_comparison_overlay(bg_img: Image.Image, t: float, duration: float,
                            box: tuple):
    """Draws animated horizontal bar chart comparing two quantities."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    font = _load_font(22)
    
    items = [
        ("Google Search", 0.3, (0, 210, 255)),
        ("ChatGPT Query", 1.0, (255, 107, 107)),
    ]
    
    bar_h = 36
    gap = 30
    total_h = len(items) * (bar_h + gap) - gap
    start_y = y1 + (bh - total_h) // 2
    
    max_bar_w = int(bw * 0.7)
    
    for i, (label, ratio, col) in enumerate(items):
        by = start_y + i * (bar_h + gap)
        
        # Label
        appear = (i / len(items)) * 0.3
        if progress < appear:
            continue
        fade = min((progress - appear) / 0.15, 1.0)
        alpha = int(220 * fade)
        
        draw.text((x1 + 10, by - 24), label, fill=(200, 200, 220, alpha), font=font)
        
        # Bar background
        draw.rounded_rectangle([x1 + 10, by, x1 + 10 + max_bar_w, by + bar_h],
                               radius=6, fill=(40, 40, 60, int(80 * fade)))
        
        # Animated bar fill
        fill_progress = min((progress - appear) / 0.4, 1.0)
        filled = int(max_bar_w * ratio * fill_progress)
        if filled > 0:
            draw.rounded_rectangle([x1 + 10, by, x1 + 10 + filled, by + bar_h],
                                   radius=6, fill=(*col, alpha))
        
        # Percentage label
        if fill_progress > 0.5:
            pct = f"{int(ratio * 100)}%"
            draw.text((x1 + 20 + filled, by + 8), pct,
                      fill=(245, 245, 245, alpha), font=font)


# ── 6. ATTENTION / TRANSFORMER ──────────────────────────────
# Use when: attention, transformer, focus, context, understand, language, token, meaning

def draw_attention_overlay(bg_img: Image.Image, t: float, duration: float,
                           box: tuple):
    """Draws text tokens with bezier curves showing self-attention links lighting up."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    tokens = ["The", "cat", "sat", "on", "the", "mat"]
    n_tokens = len(tokens)
    
    spacing = bw / (n_tokens + 1)
    positions = []
    font = _load_font(26)
    
    for i in range(n_tokens):
        tx = int(x1 + spacing * (i + 1))
        ty = int(y2 - 40)
        positions.append((tx, ty))
        
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Draw tokens
    for i, (tx, ty) in enumerate(positions):
        text = tokens[i]
        try:
            bbox = font.getbbox(text)
            tw = bbox[2] - bbox[0]
        except Exception:
            tw = len(text) * 15
        draw.text((tx - tw // 2, ty), text, fill=(245, 245, 245, 200), font=font)
    
    # Attention arcs — "cat" attends to "sat" and "mat"
    attention_pairs = [(1, 2, 0.9), (1, 5, 0.7), (3, 4, 0.5), (0, 1, 0.4)]
    
    for src, tgt, weight in attention_pairs:
        act_time = (src / n_tokens) * 0.5
        if progress <= act_time:
            continue
        conn_progress = min((progress - act_time) / 0.25, 1.0)
        
        sx, sy = positions[src]
        tx, ty = positions[tgt]
        mx = (sx + tx) / 2
        my = y1 + 30 + abs(tgt - src) * 25
        
        pts = _bezier_quad((sx, sy), (int(mx), int(my)), (tx, ty), steps=25)
        visible_pts = pts[:int(len(pts) * conn_progress)]
        
        if len(visible_pts) > 1:
            alpha = int(200 * weight * conn_progress)
            draw.line(visible_pts, fill=(0, 210, 255, alpha), width=int(2 + weight * 2))
    
    # Highlight the attended token
    if progress > 0.5:
        highlight_idx = 1  # "cat"
        hx, hy = positions[highlight_idx]
        text = tokens[highlight_idx]
        try:
            bbox = font.getbbox(text)
            tw = bbox[2] - bbox[0]
        except Exception:
            tw = len(text) * 15
        draw.text((hx - tw // 2, hy), text, fill=(255, 107, 107, 255), font=font)


# ── 7. ENERGY / COST METER ─────────────────────────────────
# Use when: energy, cost, electricity, power, kWh, watt, expensive, cheap, price, money

def draw_energy_meter_overlay(bg_img: Image.Image, t: float, duration: float,
                              box: tuple):
    """Draws a glowing gauge/speedometer that fills up to show energy usage."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + int(bh * 0.6)
    radius = min(bw, bh) // 3
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Draw arc background
    arc_start = 200  # degrees
    arc_end = 340
    for a in range(arc_start, arc_end, 2):
        rad = math.radians(a)
        ax = cx + int(radius * math.cos(rad))
        ay = cy + int(radius * math.sin(rad))
        draw.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(40, 40, 60, 120))
    
    # Fill arc with gradient (green → yellow → red)
    fill_end = arc_start + int((arc_end - arc_start) * progress * 0.85)
    for a in range(arc_start, fill_end, 2):
        ratio = (a - arc_start) / (arc_end - arc_start)
        r = int(0 + 255 * ratio)
        g = int(210 - 150 * ratio)
        b = int(100 - 100 * ratio)
        rad = math.radians(a)
        ax = cx + int(radius * math.cos(rad))
        ay = cy + int(radius * math.sin(rad))
        draw.ellipse([ax - 4, ay - 4, ax + 4, ay + 4], fill=(r, g, b, 230))
    
    # Needle
    needle_angle = arc_start + (fill_end - arc_start)
    rad = math.radians(needle_angle)
    nx = cx + int((radius - 20) * math.cos(rad))
    ny = cy + int((radius - 20) * math.sin(rad))
    draw.line([(cx, cy), (nx, ny)], fill=(245, 245, 245, 200), width=3)
    draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(108, 99, 255, 255))
    
    # Label
    font = _load_font(24)
    if progress > 0.3:
        label_alpha = int(255 * min((progress - 0.3) / 0.2, 1.0))
        draw.text((cx - 50, cy + 30), "Energy Cost", fill=(200, 200, 220, label_alpha), font=font)


# ── 8. BRAIN / THINKING ────────────────────────────────────
# Use when: think, brain, intelligence, smart, learn, know, idea, mind, human

def draw_brain_overlay(bg_img: Image.Image, t: float, duration: float,
                       box: tuple):
    """Draws a stylized brain outline with pulsing neural activity points."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Stylized brain as two overlapping ellipses
    r_main = min(bw, bh) // 4
    offset = int(r_main * 0.35)
    
    # Left hemisphere
    for angle in range(0, 360, 3):
        wobble = 6 * math.sin(angle * 0.1 + t * 2)
        rad = math.radians(angle)
        lx = cx - offset + int((r_main + wobble) * math.cos(rad))
        ly = cy + int((r_main * 1.1 + wobble * 0.5) * math.sin(rad))
        draw.ellipse([lx - 2, ly - 2, lx + 2, ly + 2], fill=(108, 99, 255, 100))
    
    # Right hemisphere
    for angle in range(0, 360, 3):
        wobble = 6 * math.sin(angle * 0.1 + t * 2 + 1)
        rad = math.radians(angle)
        rx = cx + offset + int((r_main + wobble) * math.cos(rad))
        ry = cy + int((r_main * 1.1 + wobble * 0.5) * math.sin(rad))
        draw.ellipse([rx - 2, ry - 2, rx + 2, ry + 2], fill=(0, 210, 255, 100))
    
    # Neural activity nodes that pulse
    import random
    rng = random.Random(7)
    n_nodes = 12
    for i in range(n_nodes):
        appear_time = (i / n_nodes) * 0.6
        if progress < appear_time:
            continue
        
        nx = cx + rng.randint(-r_main, r_main)
        ny = cy + rng.randint(int(-r_main * 0.9), int(r_main * 0.9))
        
        pulse = 0.5 + 0.5 * math.sin(t * 3 + i * 1.2)
        node_r = int(4 + 3 * pulse)
        alpha = int(150 + 105 * pulse)
        col = (255, 210, 50) if i % 3 == 0 else (108, 99, 255)
        draw.ellipse([nx - node_r, ny - node_r, nx + node_r, ny + node_r],
                     fill=(*col, alpha))


# ── 9. LOCK / SHIELD (SAFETY/SECURITY) ─────────────────────
# Use when: safe, privacy, secure, protect, danger, risk, trust, bias, ethical

def draw_shield_overlay(bg_img: Image.Image, t: float, duration: float,
                        box: tuple):
    """Draws an animated shield/lock icon with a scanning line effect."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Shield shape (pentagon-ish)
    s = min(bw, bh) // 4
    shield_pts = [
        (cx, cy - s),               # top
        (cx + int(s * 0.9), cy - int(s * 0.4)),  # top-right
        (cx + int(s * 0.7), cy + int(s * 0.5)),   # bottom-right
        (cx, cy + s),                # bottom
        (cx - int(s * 0.7), cy + int(s * 0.5)),   # bottom-left
        (cx - int(s * 0.9), cy - int(s * 0.4)),   # top-left
    ]
    
    # Shield fill with fade-in
    fill_alpha = int(50 * progress)
    draw.polygon(shield_pts, fill=(108, 99, 255, fill_alpha),
                 outline=(108, 99, 255, int(200 * progress)), width=3)
    
    # Checkmark inside
    if progress > 0.5:
        check_fade = min((progress - 0.5) / 0.2, 1.0)
        ca = int(255 * check_fade)
        check_pts = [
            (cx - int(s * 0.25), cy + int(s * 0.05)),
            (cx - int(s * 0.05), cy + int(s * 0.25)),
            (cx + int(s * 0.3), cy - int(s * 0.2)),
        ]
        draw.line(check_pts, fill=(0, 255, 140, ca), width=4, joint="round")
    
    # Scanning line effect
    scan_y = y1 + int((t * 80) % bh)
    draw.line([(x1 + 40, scan_y), (x2 - 40, scan_y)], fill=(0, 210, 255, 30), width=2)


# ── 10. GLOBE / CONNECTIONS ─────────────────────────────────
# Use when: world, global, internet, scale, billion, trillion, million, people, everyone

def draw_globe_overlay(bg_img: Image.Image, t: float, duration: float,
                       box: tuple):
    """Draws a rotating wire-frame globe with connection arcs."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    radius = min(bw, bh) // 4
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    rotation = t * 0.5  # slow rotation
    
    # Outer circle
    alpha_main = int(180 * progress)
    # Approximate circle with many small segments
    prev = None
    for a in range(0, 362, 4):
        rad = math.radians(a)
        px = cx + int(radius * math.cos(rad))
        py = cy + int(radius * math.sin(rad))
        if prev is not None:
            draw.line([prev, (px, py)], fill=(108, 99, 255, alpha_main), width=2)
        prev = (px, py)
    
    # Latitude lines
    for lat_offset in [-0.5, 0, 0.5]:
        ry = int(radius * abs(math.cos(math.asin(max(-1, min(1, lat_offset))))))
        ly = cy + int(radius * lat_offset)
        # Ellipse (flattened)
        prev = None
        for a in range(0, 362, 6):
            rad = math.radians(a)
            px = cx + int(ry * math.cos(rad))
            py = ly + int(ry * 0.15 * math.sin(rad))
            if prev is not None:
                draw.line([prev, (px, py)], fill=(108, 99, 255, int(60 * progress)), width=1)
            prev = (px, py)
    
    # Longitude lines (rotating)
    for lon_angle in [0, 60, 120]:
        a = lon_angle + rotation * 30
        rad = math.radians(a)
        # Vertical ellipse
        prev = None
        for v in range(0, 362, 6):
            vrad = math.radians(v)
            px = cx + int(radius * math.cos(vrad) * math.cos(rad) * 0.5)
            py = cy + int(radius * math.sin(vrad))
            if prev is not None:
                draw.line([prev, (px, py)], fill=(0, 210, 255, int(50 * progress)), width=1)
            prev = (px, py)
    
    # Pulsing connection nodes
    import random
    rng = random.Random(17)
    for i in range(6):
        appear = (i / 6) * 0.5
        if progress < appear:
            continue
        a = rng.uniform(0, 360) + rotation * 20
        lat = rng.uniform(-0.7, 0.7)
        rad = math.radians(a)
        r_at_lat = radius * math.cos(math.asin(max(-1, min(1, lat))))
        nx = cx + int(r_at_lat * math.cos(rad) * 0.5)
        ny = cy + int(radius * lat)
        
        pulse = 0.5 + 0.5 * math.sin(t * 3 + i)
        nr = int(4 + 3 * pulse)
        draw.ellipse([nx - nr, ny - nr, nx + nr, ny + nr],
                     fill=(255, 210, 50, int(200 * pulse)))


# ── 11. GEAR / MECHANISM ───────────────────────────────────
# Use when: work, build, create, tool, mechanism, system, machine, operate, function, run

def draw_gears_overlay(bg_img: Image.Image, t: float, duration: float,
                       box: tuple):
    """Draws interlocking gears that rotate."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    gears = [
        (x1 + bw // 3, y1 + bh // 2, min(bw, bh) // 6, 8, 1),
        (x1 + int(bw * 0.62), y1 + bh // 2 - 20, min(bw, bh) // 8, 6, -1),
        (x1 + int(bw * 0.55), y1 + bh // 2 + int(min(bw, bh) * 0.28), min(bw, bh) // 10, 5, 1),
    ]
    
    for gx, gy, gr, teeth, direction in gears:
        angle_offset = t * 40 * direction
        alpha = int(180 * progress)
        col = (108, 99, 255, alpha)
        
        # Outer ring with teeth
        for a_deg in range(0, 360, 3):
            a = a_deg + angle_offset
            rad = math.radians(a)
            # Tooth bump
            tooth_period = 360 / teeth
            tooth_phase = (a % tooth_period) / tooth_period
            bump = 1.0 + 0.15 * max(0, 1.0 - abs(tooth_phase - 0.5) * 4)
            
            px = gx + int(gr * bump * math.cos(rad))
            py = gy + int(gr * bump * math.sin(rad))
            draw.ellipse([px - 2, py - 2, px + 2, py + 2], fill=col)
        
        # Inner circle
        ir = gr // 3
        prev = None
        for a_deg in range(0, 362, 8):
            rad = math.radians(a_deg)
            px = gx + int(ir * math.cos(rad))
            py = gy + int(ir * math.sin(rad))
            if prev:
                draw.line([prev, (px, py)], fill=col, width=2)
            prev = (px, py)
        
        # Center dot
        draw.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(0, 210, 255, alpha))


# ── 12. SCALE / BALANCE ────────────────────────────────────
# Use when: balance, trade-off, accuracy, bias, fair, equal, vs, pros, cons

def draw_scale_overlay(bg_img: Image.Image, t: float, duration: float,
                       box: tuple):
    """Draws a balance scale that tips with animation."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    alpha = int(200 * progress)
    
    # Tilt oscillates then settles
    if progress < 0.7:
        tilt = math.sin(progress * 8) * 15 * (1 - progress / 0.7)
    else:
        tilt = -8  # settles slightly tipped
    
    tilt_rad = math.radians(tilt)
    
    # Pivot (triangle at top)
    pivot_y = cy - int(bh * 0.25)
    draw.polygon([
        (cx, pivot_y - 10),
        (cx - 12, pivot_y + 8),
        (cx + 12, pivot_y + 8)
    ], fill=(108, 99, 255, alpha))
    
    # Stand
    draw.line([(cx, pivot_y + 8), (cx, cy + int(bh * 0.3))], fill=(108, 99, 255, alpha), width=3)
    draw.line([(cx - 40, cy + int(bh * 0.3)), (cx + 40, cy + int(bh * 0.3))],
              fill=(108, 99, 255, alpha), width=3)
    
    # Beam
    beam_len = int(bw * 0.35)
    lx = cx - int(beam_len * math.cos(tilt_rad))
    ly = pivot_y - int(beam_len * math.sin(tilt_rad))
    rx = cx + int(beam_len * math.cos(tilt_rad))
    ry = pivot_y + int(beam_len * math.sin(tilt_rad))
    draw.line([(lx, ly), (rx, ry)], fill=(200, 200, 220, alpha), width=3)
    
    # Pans (circles)
    pan_r = 20
    draw.ellipse([lx - pan_r, ly + 10, lx + pan_r, ly + 10 + pan_r],
                 fill=(0, 210, 255, int(alpha * 0.4)), outline=(0, 210, 255, alpha), width=2)
    draw.ellipse([rx - pan_r, ry + 10, rx + pan_r, ry + 10 + pan_r],
                 fill=(255, 107, 107, int(alpha * 0.4)), outline=(255, 107, 107, alpha), width=2)
    
    # Labels
    font = _load_font(20)
    if progress > 0.4:
        la = int(255 * min((progress - 0.4) / 0.2, 1.0))
        draw.text((lx - 28, ly + 40), "Speed", fill=(0, 210, 255, la), font=font)
        draw.text((rx - 36, ry + 40), "Accuracy", fill=(255, 107, 107, la), font=font)


# ── 13. MAGNIFYING GLASS / SEARCH ──────────────────────────
# Use when: search, find, look, discover, explore, examine, investigate, pattern

def draw_magnify_overlay(bg_img: Image.Image, t: float, duration: float,
                         box: tuple):
    """Draws a magnifying glass scanning over hidden patterns."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Background noise dots (the "data")
    import random
    rng = random.Random(99)
    for _ in range(60):
        dx = rng.randint(x1 + 20, x2 - 20)
        dy = rng.randint(y1 + 20, y2 - 20)
        draw.ellipse([dx - 2, dy - 2, dx + 2, dy + 2], fill=(60, 60, 80, 60))
    
    # Magnifying glass position — oscillates horizontally
    mag_x = cx + int(80 * math.sin(t * 1.2))
    mag_y = cy + int(30 * math.cos(t * 0.8))
    mag_r = min(bw, bh) // 6
    
    # Lens glow area
    draw.ellipse([mag_x - mag_r, mag_y - mag_r, mag_x + mag_r, mag_y + mag_r],
                 fill=(108, 99, 255, 15),
                 outline=(108, 99, 255, int(160 * progress)), width=3)
    
    # Revealed pattern dots inside the lens
    for _ in range(20):
        px = rng.randint(mag_x - mag_r + 10, mag_x + mag_r - 10)
        py = rng.randint(mag_y - mag_r + 10, mag_y + mag_r - 10)
        dist = math.sqrt((px - mag_x)**2 + (py - mag_y)**2)
        if dist < mag_r - 10:
            draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 210, 255, 180))
    
    # Handle
    handle_x = mag_x + int(mag_r * 0.7)
    handle_y = mag_y + int(mag_r * 0.7)
    draw.line([(mag_x + int(mag_r * 0.6), mag_y + int(mag_r * 0.6)),
               (handle_x + 30, handle_y + 30)],
              fill=(150, 150, 170, int(200 * progress)), width=5)


# ── 14. TIMELINE / HISTORY ─────────────────────────────────
# Use when: year, history, timeline, past, future, 1956, 2024, 2030, evolution, progress

def draw_timeline_overlay(bg_img: Image.Image, t: float, duration: float,
                          box: tuple):
    """Draws a horizontal timeline with milestone dots that light up."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    milestones = [
        ("1956", "AI Born"),
        ("1997", "Deep Blue"),
        ("2012", "AlexNet"),
        ("2017", "Transformers"),
        ("2022", "ChatGPT"),
        ("Now", "???"),
    ]
    n = len(milestones)
    spacing = (bw - 80) / (n - 1)
    font = _load_font(18)
    font_sm = _load_font(14)
    
    # Base line
    draw.line([(x1 + 40, cy), (x2 - 40, cy)], fill=(60, 60, 80, 150), width=2)
    
    # Progress fill
    fill_x = x1 + 40 + int((bw - 80) * progress)
    draw.line([(x1 + 40, cy), (fill_x, cy)], fill=(108, 99, 255, 200), width=2)
    
    for i, (year, label) in enumerate(milestones):
        mx = int(x1 + 40 + i * spacing)
        appear = (i / n) * 0.8
        if progress < appear:
            continue
        
        fade = min((progress - appear) / 0.1, 1.0)
        alpha = int(255 * fade)
        
        # Dot
        is_active = progress >= appear + 0.05
        dot_r = 8 if is_active else 5
        col = (0, 210, 255) if is_active else (80, 80, 100)
        
        if is_active:
            draw.ellipse([mx - dot_r - 4, cy - dot_r - 4, mx + dot_r + 4, cy + dot_r + 4],
                         fill=(*col, 40))
        draw.ellipse([mx - dot_r, cy - dot_r, mx + dot_r, cy + dot_r],
                     fill=(*col, alpha))
        
        # Year above
        draw.text((mx - 16, cy - 30), year, fill=(200, 200, 220, alpha), font=font)
        # Label below
        draw.text((mx - 24, cy + 16), label, fill=(150, 150, 170, alpha), font=font_sm)


# ── 15. LIGHTBULB / IDEA ───────────────────────────────────
# Use when: idea, insight, realize, aha, discover, surprising, fact, mind-blown, wow

def draw_lightbulb_overlay(bg_img: Image.Image, t: float, duration: float,
                           box: tuple):
    """Draws a premium 3B1B-style lightbulb that turns on with a glowing filament and rays."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + int(bh * 0.4)
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    bulb_r = min(bw, bh) // 6
    
    alpha = int(255 * progress)
    
    # 1. Base / Socket (Detailed with ridges)
    base_w = bulb_r * 0.6
    base_y = cy + bulb_r - 5
    for i in range(4):
        y_ridge = base_y + i * 12
        w_ridge = base_w - (i * 2)
        draw.line([(cx - w_ridge, y_ridge), (cx + w_ridge, y_ridge)], 
                  fill=(180, 180, 200, alpha), width=4)
    
    # Bottom contact point
    draw.ellipse([cx - 8, base_y + 44, cx + 8, base_y + 54], fill=(120, 120, 140, alpha))
    
    # 2. Bulb Glass (Outline + bottom curve)
    # The bulb is mostly a circle, but tapers at the bottom.
    # We will draw the main circular part, and two lines connecting to the base.
    draw.arc([cx - bulb_r, cy - bulb_r, cx + bulb_r, cy + bulb_r], 
             start=140, end=40, fill=(200, 210, 255, int(alpha * 0.6)), width=3)
    draw.line([(cx - bulb_r*0.76, cy + bulb_r*0.64), (cx - base_w + 2, base_y)], 
              fill=(200, 210, 255, int(alpha * 0.6)), width=3)
    draw.line([(cx + bulb_r*0.76, cy + bulb_r*0.64), (cx + base_w - 2, base_y)], 
              fill=(200, 210, 255, int(alpha * 0.6)), width=3)
              
    # 3. Filament Supports (Stems)
    stem_y = cy + 20
    draw.line([(cx - 15, base_y), (cx - 20, stem_y)], fill=(150, 150, 170, alpha), width=2)
    draw.line([(cx + 15, base_y), (cx + 20, stem_y)], fill=(150, 150, 170, alpha), width=2)
    
    # 4. "On" Glow and Filament
    if progress > 0.4:
        glow_intensity = min((progress - 0.4) / 0.2, 1.0)
        pulse = 0.85 + 0.15 * math.sin(t * 4)
        
        # Filament (Glowing 'M' shape)
        fil_color = (255, 245, 180, int(255 * glow_intensity * pulse))
        draw.line([(cx - 20, stem_y), (cx - 10, stem_y - 25), 
                   (cx, stem_y - 10), (cx + 10, stem_y - 25), 
                   (cx + 20, stem_y)], fill=fil_color, width=3)
        
        # Gaussian blurred ambient glow layer
        glow_layer = Image.new("RGBA", bg_img.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)
        glow_radius = bulb_r * 1.5
        
        # Draw a solid ellipse on the transparent layer and blur it heavily
        glow_draw.ellipse([cx - glow_radius, cy - glow_radius, cx + glow_radius, cy + glow_radius], 
                          fill=(255, 210, 50, int(60 * glow_intensity * pulse)))
        
        from PIL import ImageFilter
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=30))
        bg_img.paste(Image.alpha_composite(bg_img.convert("RGBA"), glow_layer).convert("RGB"))
        draw = ImageDraw.Draw(bg_img, "RGBA") # Refresh draw object
    
    # 5. Ray lines (Soft, radiating outwards)
    if progress > 0.6:
        ray_fade = min((progress - 0.6) / 0.2, 1.0)
        n_rays = 8
        for i in range(n_rays):
            a = (360 / n_rays) * i + t * 15  # Slow rotation
            rad = math.radians(a)
            inner = bulb_r + 20
            outer = bulb_r + 40 + int(15 * ray_fade)
            ix = cx + int(inner * math.cos(rad))
            iy = cy + int(inner * math.sin(rad))
            ox = cx + int(outer * math.cos(rad))
            oy = cy + int(outer * math.sin(rad))
            
            draw.line([(ix, iy), (ox, oy)], fill=(255, 210, 50, int(140 * ray_fade)), width=3)


# ── 16. FOLLOW CTA ─────────────────────────────────────────
# Use when: follow, @matterofai, subscribe, CTA, explain, last slide

def draw_follow_cta_overlay(bg_img: Image.Image, t: float, duration: float,
                            box: tuple):
    """Draws an animated 'follow' call-to-action with a pulsing button."""
    draw = ImageDraw.Draw(bg_img, "RGBA")
    x1, y1, x2, y2 = box
    bw = x2 - x1
    bh = y2 - y1
    cx = x1 + bw // 2
    cy = y1 + bh // 2
    
    progress = min(t / max(duration * 0.8, 0.01), 1.0)
    
    # Pulsing ring
    pulse = 0.7 + 0.3 * math.sin(t * 3)
    ring_r = int(min(bw, bh) // 5 * pulse)
    alpha = int(120 * progress * pulse)
    draw.ellipse([cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r],
                 outline=(108, 99, 255, alpha), width=3)
    
    # Inner ring
    inner_r = ring_r - 8
    if inner_r > 0:
        draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
                     outline=(0, 210, 255, int(alpha * 0.6)), width=2)
    
    # Plus icon
    if progress > 0.3:
        plus_fade = min((progress - 0.3) / 0.2, 1.0)
        plus_alpha = int(255 * plus_fade)
        ps = 14
        draw.line([(cx - ps, cy), (cx + ps, cy)], fill=(245, 245, 245, plus_alpha), width=3)
        draw.line([(cx, cy - ps), (cx, cy + ps)], fill=(245, 245, 245, plus_alpha), width=3)
    
    # Radiating dots
    if progress > 0.5:
        dot_fade = min((progress - 0.5) / 0.3, 1.0)
        for i in range(6):
            a = (360 / 6) * i + t * 30
            rad = math.radians(a)
            dr = ring_r + 20 + int(15 * math.sin(t * 2 + i))
            dx = cx + int(dr * math.cos(rad))
            dy = cy + int(dr * math.sin(rad))
            draw.ellipse([dx - 3, dy - 3, dx + 3, dy + 3],
                         fill=(108, 99, 255, int(150 * dot_fade)))


# ════════════════════════════════════════════════════════════
#  ANIMATION MAP — maps semantic "anim_type" tags to functions
# ════════════════════════════════════════════════════════════

OVERLAY_REGISTRY = {
    "neural_net":   draw_neural_net_overlay,
    "vectors":      draw_vector_space_overlay,
    "data_flow":    draw_data_flow_overlay,
    "binary":       draw_binary_overlay,
    "comparison":   draw_comparison_overlay,
    "attention":    draw_attention_overlay,
    "energy":       draw_energy_meter_overlay,
    "brain":        draw_brain_overlay,
    "shield":       draw_shield_overlay,
    "globe":        draw_globe_overlay,
    "gears":        draw_gears_overlay,
    "scale":        draw_scale_overlay,
    "magnify":      draw_magnify_overlay,
    "timeline":     draw_timeline_overlay,
    "lightbulb":    draw_lightbulb_overlay,
    "follow_cta":   draw_follow_cta_overlay,
}


def draw_overlay_by_type(bg_img: Image.Image, anim_type: str, t: float,
                         duration: float, box: tuple):
    """Look up and render the right overlay by its type tag."""
    fn = OVERLAY_REGISTRY.get(anim_type)
    if fn:
        fn(bg_img, t, duration, box)
    else:
        # Silent fallback to lightbulb
        draw_lightbulb_overlay(bg_img, t, duration, box)
