try:
    from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, VideoClip, CompositeAudioClip, CompositeVideoClip, vfx
except ImportError:
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips, VideoClip, CompositeAudioClip, CompositeVideoClip, vfx
from kokoro import KPipeline
import soundfile as sf
import numpy as np
import os
import re
import math

from animations import (
    REEL_W, REEL_H, FPS, COLORS,
    create_gradient_frame,
    render_text_reveal_frame,
    render_progress_bar,
    render_slide_badge,
    ParticleSystem,
    draw_grid_pattern,
    draw_dot_grid,
    draw_overlay_by_type,
    _load_font,
)
from PIL import Image, ImageDraw
import textwrap
from config import FONT_BOLD

# Initialize Kokoro TTS pipeline once (downloads model on first run)
_tts_pipeline = KPipeline(lang_code='a')  # 'a' = American English

def normalize_text_for_tts(text: str) -> str:
    """Preprocess slide text so that acronyms, units, and tags are read naturally by Kokoro."""
    # 1. Strip emojis and other non-pronounceable symbols
    text = re.sub(r'[\U00010000-\U0010ffff]', '', text)
    
    # 2. Replace specific social tags and branding
    text = text.replace("@matterofai", "matter of A I")
    text = text.replace("matterofai", "matter of A I")
    
    # 3. Replace common abbreviations with spoken equivalents
    # Match numbers followed by M/m (e.g. 10M, 1.5M, 10 M, 10m)
    text = re.sub(r'(\b\d+(?:\.\d+)?)\s*[Mm]\b', r'\1 million', text)
    # Match numbers followed by B/b (e.g. 5B, 5 B, 5b)
    text = re.sub(r'(\b\d+(?:\.\d+)?)\s*[Bb]\b', r'\1 billion', text)
    # Match numbers followed by T/t (e.g. 1T, 1 T, 1t)
    text = re.sub(r'(\b\d+(?:\.\d+)?)\s*[Tt]\b', r'\1 trillion', text)
    
    # Match kWh/kwh/KWH/K-W-H
    text = re.sub(r'\b[Kk][Ww][Hh]\b', 'kilowatt hours', text)
    text = re.sub(r'\b[Kk]-[Ww]-[Hh]\b', 'kilowatt hours', text)
    
    # 4. Spell out common acronyms
    text = re.sub(r'\b[Aa][Ii]\b', 'A I', text)
    text = re.sub(r'\b[Gg][Pp][Tt]\b', 'G P T', text)
    text = re.sub(r'\b[Ll][Ll][Mm]\b', 'L L M', text)
    text = re.sub(r'\b[Ll][Ll][Mm][Ss]\b', 'L L Ms', text)
    text = re.sub(r'\b[Gg][Pp][Uu]\b', 'G P U', text)
    text = re.sub(r'\b[Gg][Pp][Uu][Ss]\b', 'G P Us', text)
    
    # Clean up multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# ════════════════════════════════════════════════════════════
#  CONTENT-AWARE ANIMATION CLASSIFIER
#
#  Instead of random graphs, each slide gets an animation
#  that visually matches what the slide is ABOUT.
#
#  Priority: exact concept match → topic-level match → fallback
# ════════════════════════════════════════════════════════════

# Weighted keyword groups — first match wins, so order matters
ANIMATION_MAP = [
    # (animation_type, [keywords/phrases])
    ("follow_cta",  ["follow", "@matterofai", "matterofai", "subscribe", "explain ai"]),
    ("neural_net",  ["neural net", "neural network", "neuron", "deep learning", "parameter", "weight", "layer", "model architecture", "perceptron"]),
    ("vectors",     ["vector", "embedding", "dimension", "coordinate", "represent", "meaning of words", "word2vec", "semantic space"]),
    ("attention",   ["attention", "transformer", "self-attention", "context window", "token", "tokeniz"]),
    ("data_flow",   ["convert", "pipeline", "transform", "input", "output", "process", "step by step", "happens when you", "query", "request", "send"]),
    ("binary",      ["number", "binary", "digit", "encode", "tokenize", "0s and 1s", "doesn't know words", "knows numbers"]),
    ("comparison",  ["compare", "versus", " vs ", "better", "worse", "times more", "10x", "5x", "3x", "faster", "slower"]),
    ("energy",      ["energy", "electricity", "power", "kwh", "kilowatt", "watt", "expensive", "cost", "price", "carbon", "emission"]),
    ("brain",       ["think", "brain", "intelligence", "human", "consciousness", "smart", "mind", "cognitive"]),
    ("shield",      ["safe", "privacy", "security", "protect", "danger", "risk", "trust", "bias", "ethical", "censor", "alignment", "guardrail"]),
    ("globe",       ["world", "global", "internet", "scale", "billion", "trillion", "million", "people", "everyone", "countries"]),
    ("gears",       ["work", "build", "create", "tool", "mechanism", "system", "machine", "operate", "function", "run", "behind the scenes"]),
    ("scale",       ["balance", "trade-off", "accuracy", "tradeoff", "fair", "equal", "pros and cons", "advantage"]),
    ("magnify",     ["search", "find", "look", "discover", "explore", "pattern", "detect", "recognize", "identify"]),
    ("timeline",    ["year", "history", "timeline", "1956", "1997", "2012", "2017", "2022", "2023", "2024", "2025", "evolution", "invented"]),
    ("lightbulb",   ["idea", "insight", "realize", "surprising", "fact", "mind", "wow", "believe", "imagine", "crazy"]),
]


def classify_slide_animation(slide_text: str, slide_num: int, total_slides: int) -> str:
    """Determine which animation overlay best matches this slide's content."""
    text_lower = slide_text.lower()
    
    # Rule 1: Last slide is almost always a CTA
    if slide_num == total_slides:
        if any(w in text_lower for w in ["follow", "matterofai", "explain"]):
            return "follow_cta"
    
    # Rule 2: First slide (hook) — use lightbulb for surprise/curiosity
    if slide_num == 1:
        # Unless it clearly maps to something specific
        for anim_type, keywords in ANIMATION_MAP:
            if anim_type in ("follow_cta", "lightbulb"):
                continue
            for kw in keywords:
                if kw in text_lower:
                    return anim_type
        return "lightbulb"  # Default for hooks — represents the "aha" moment
    
    # Rule 3: Semantic keyword matching
    for anim_type, keywords in ANIMATION_MAP:
        for kw in keywords:
            if kw in text_lower:
                return anim_type
    
    # Rule 4: Position-based fallback (not random — based on where we are in the story)
    position_ratio = slide_num / total_slides
    if position_ratio < 0.3:
        return "magnify"      # early slides: exploring / setting context
    elif position_ratio < 0.6:
        return "data_flow"    # middle slides: explaining how it works
    elif position_ratio < 0.85:
        return "lightbulb"    # later slides: insight / takeaway
    else:
        return "follow_cta"   # final: CTA


def text_to_speech(text: str, output_path: str):
    """Convert slide text to audio using Kokoro TTS."""
    normalized_text = normalize_text_for_tts(text)
    print(f"    [TTS Input] Original: '{text.strip()}' -> Normalized: '{normalized_text}'")
    chunks = []
    for _, _, audio in _tts_pipeline(normalized_text, voice='am_echo', speed=1.0):
        chunks.append(audio)
    full_audio = np.concatenate(chunks)
    
    # Pad with 0.8s of silence (24000 Hz samplerate)
    silence = np.zeros(int(24000 * 0.8))
    full_audio_padded = np.concatenate([full_audio, silence])
    sf.write(output_path, full_audio_padded, 24000)


def create_animated_slide_clip(text: str, audio_path: str, slide_num: int, total: int, 
                               duration: float, particles: ParticleSystem) -> VideoClip:
    """Creates a dynamic video clip for a single slide with content-aware visuals."""
    
    # Classify what animation this slide should get
    anim_type = classify_slide_animation(text, slide_num, total)
    print(f"    [Visual] Slide {slide_num}: '{anim_type}' overlay")
    
    def make_frame(t):
        W_large, H_large = 1188, 2112
        
        # 1. Base gradient background on larger canvas
        bg_array = create_gradient_frame(W_large, H_large, 
                                         color_top=COLORS["bg_deep"], 
                                         color_bottom=COLORS["bg_dark"],
                                         t=t + slide_num*10)
        
        # 2. Draw coordinate grids and particles
        bg_img = Image.fromarray(bg_array).convert("RGBA")
        draw_grid_pattern(bg_img, spacing=88, color=(30, 30, 50, 45))
        draw_dot_grid(bg_img, spacing=44, color=(108, 99, 255, 20), radius=1.65)
        
        # Set particle system limits to match larger size
        particles.w = W_large
        particles.h = H_large
        particles.draw_on(bg_img, t + slide_num*10)
        
        # 3. Content-aware overlay in the lower half of the frame
        anim_box = (130, H_large // 2 + 50, W_large - 130, H_large - 330)
        draw_overlay_by_type(bg_img, anim_type, t, duration, anim_box)
            
        bg_array = np.array(bg_img.convert("RGB"))
        
        # 4. Draw text reveal (slightly larger font on larger canvas)
        frame_large = render_text_reveal_frame(text, t, duration, 
                                               w=W_large, h=H_large,
                                               bg_array=bg_array, font_size=78)
        
        # 5. Apply Ken Burns camera motion (zoom & pan)
        p = min(t / max(duration, 0.01), 1.0)
        
        # Alternate zoom-in and zoom-out
        if slide_num % 2 == 0:
            z = 1.00 + 0.08 * p  # Zoom in from 1.0 to 1.08
        else:
            z = 1.08 - 0.08 * p  # Zoom out from 1.08 to 1.0

        w_crop = int(W_large / z)
        h_crop = int(H_large / z)
        
        # Subtle drift centering
        if slide_num % 2 == 0:
            drift_x = 25 * p
            drift_y = 15 * p
        else:
            drift_x = -25 * p
            drift_y = -15 * p
            
        cx = W_large // 2 + drift_x
        cy = H_large // 2 + drift_y
        
        x1 = max(0, min(W_large - w_crop, int(cx - w_crop / 2)))
        y1 = max(0, min(H_large - h_crop, int(cy - h_crop / 2)))
        x2 = x1 + w_crop
        y2 = y1 + h_crop
        
        img_large = Image.fromarray(frame_large)
        cropped = img_large.crop((x1, y1, x2, y2))
        resized = cropped.resize((REEL_W, REEL_H), Image.Resampling.BILINEAR)
        
        # 6. Render fixed UI overlays in screen-space
        img_ui = resized.convert("RGBA")
        draw = ImageDraw.Draw(img_ui)
        
        # Accent bar
        draw.rectangle([60, 100, 80, REEL_H - 100], fill=COLORS["accent"])
        
        # Slide counter badge
        badge = render_slide_badge(slide_num, total)
        img_ui.paste(badge, (120, 100), badge)
        
        # Progress bar at bottom
        prog = render_progress_bar(slide_num, total, REEL_W, 6)
        img_ui.paste(prog, (0, REEL_H - 6), prog)
        
        # Branding only on first and last slide
        if slide_num == 1 or slide_num == total:
            font_small = _load_font(36)
            draw.text((120, REEL_H - 160), "@matterofai",
                      fill=(*COLORS["accent"], 200), font=font_small)
            
        return np.array(img_ui.convert("RGB"))
        
    audio = AudioFileClip(audio_path)
    # The audio file duration already includes 0.8s silence. Video duration matches exactly.
    duration = audio.duration
    
    return VideoClip(make_frame, duration=duration).set_audio(audio)

def create_reel(slides: list[str], topic: str) -> str:
    """
    Takes slide texts, creates a vertical animated video reel.
    Returns path to final video.
    """
    os.makedirs("queue", exist_ok=True)
    clips = []
    
    # Initialize a persistent particle system that continues across cuts
    particles = ParticleSystem(count=40)
    
    print("🎬 Generating reel audio and frames...")
    
    for i, slide_text in enumerate(slides):
        audio_path = f"queue/audio_{i}.wav"
        text_to_speech(slide_text, audio_path)
        audio = AudioFileClip(audio_path)
        duration = audio.duration
        
        clip = create_animated_slide_clip(slide_text, audio_path, i+1, len(slides), duration, particles)
        clips.append(clip)
        print(f"  ✅ Slide {i+1} clip created ({duration:.1f}s)")

    print("🎞️ Compositing clips with crossfades...")
    # Build timeline of clips with overlap transitions
    overlap = 0.5
    positioned_clips = []
    current_time = 0.0
    
    for i, clip in enumerate(clips):
        if i == 0:
            positioned_clips.append(clip.set_start(0.0))
            current_time = clip.duration
        else:
            start_time = current_time - overlap
            faded_clip = clip.set_start(start_time).crossfadein(overlap)
            positioned_clips.append(faded_clip)
            current_time = start_time + clip.duration
            
    final = CompositeVideoClip(positioned_clips)

    # Add background music if available
    bg_music_path = "assets/music/lofi_bg_1.mp3"
    if os.path.exists(bg_music_path):
        try:
            bg_music = AudioFileClip(bg_music_path)
            bg_music = bg_music.subclip(0, final.duration).volumex(0.08)
            final_audio = CompositeAudioClip([final.audio, bg_music])
            final = final.set_audio(final_audio)
            print("🎵 Mixed background music into Reel")
        except Exception as ae:
            print(f"⚠️ Failed to mix background music: {ae}")

    safe_topic = topic.lower().replace(" ", "_")[:30]
    output_path = f"queue/{safe_topic}_reel.mp4"
    
    print("🚀 Writing final video (this may take a minute)...")
    final.write_videofile(
        output_path,
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        logger=None
    )
    
    print(f"✅ Reel created → {output_path}")
    return output_path


# Quick test
if __name__ == "__main__":
    test_slides = [
        "GPT doesn't know words. It knows numbers.",
        "Every word you type gets converted to a vector.",
        "Like GPS coordinates, but for meaning.",
        "OpenAI trained GPT-4 on 1 trillion words.",
        "It understands context through geometry, not grammar.",
        "Follow @matterofai — I explain AI like nobody else does."
    ]
    create_reel(test_slides, "how gpt works test")