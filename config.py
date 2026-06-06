from dotenv import load_dotenv
import os

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID")
INSTAGRAM_ACCESS_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN")
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")

# Enable dry run if explicitly requested or if Instagram credentials are missing
DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes") or not INSTAGRAM_ACCESS_TOKEN or not INSTAGRAM_ACCOUNT_ID


# ── Visual Design System ────────────────────────────────────

# Font paths (in priority order)
FONT_BOLD = "assets/fonts/Inter-Bold.otf"
FONT_FALLBACKS = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]

# Canvas dimensions
CAROUSEL_W, CAROUSEL_H = 1080, 1080
REEL_W, REEL_H = 1080, 1920

# Color palettes for slide design templates
PALETTES = {
    "gradient_mesh": {
        "bg_top":    (20, 10, 50),
        "bg_bottom": (8, 8, 30),
        "accent":    (108, 99, 255),
        "accent2":   (0, 210, 255),
        "text":      (245, 245, 245),
        "text_dim":  (160, 160, 180),
    },
    "glassmorphism": {
        "bg_top":    (30, 15, 60),
        "bg_bottom": (10, 5, 35),
        "accent":    (140, 120, 255),
        "accent2":   (255, 150, 200),
        "text":      (255, 255, 255),
        "text_dim":  (200, 200, 220),
        "card_bg":   (255, 255, 255, 15),   # semi-transparent white
        "card_border": (255, 255, 255, 40),
    },
    "neon_glow": {
        "bg":        (5, 5, 15),
        "accent":    (0, 255, 170),
        "accent2":   (255, 0, 200),
        "text":      (240, 240, 240),
        "text_dim":  (120, 120, 140),
        "grid":      (20, 40, 40, 30),
    },
    "circuit_board": {
        "bg":        (10, 12, 18),
        "accent":    (0, 200, 255),
        "accent2":   (108, 99, 255),
        "text":      (230, 240, 255),
        "text_dim":  (100, 120, 150),
        "trace":     (0, 200, 255, 25),
    },
    "deep_space": {
        "bg_center": (25, 15, 60),
        "bg_edge":   (5, 3, 12),
        "accent":    (180, 130, 255),
        "accent2":   (255, 200, 100),
        "text":      (240, 235, 255),
        "text_dim":  (140, 130, 170),
    },
}

# Trending sources configuration
TRENDING_ENABLED = os.getenv("TRENDING_ENABLED", "true").lower() in ("true", "1", "yes")