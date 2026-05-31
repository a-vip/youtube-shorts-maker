import os

# core video constraints
MAX_CLIP_DURATION = 58  # Maximum clip length (under 60s for YouTube Shorts)
MIN_CLIP_DURATION = 15  # Minimum duration to capture meaningful content
MAX_CLIPS_TO_GENERATE = 5

# subtitle styling and preset configurations
SUBTITLE_STYLE_PRESET = "viral_yellow"  # Default preset: viral_yellow, viral_cyan, classic_white, minimal_dark, none
CAPTION_FONT_SIZE = 72
CAPTION_COLOR = "white"
CAPTION_OUTLINE = True

# Platform resolution presets
DIMENSION_PRESET = "9:16 Vertical"  # Default preset: 9:16 Vertical, 16:9 Landscape, 1:1 Square
OUTPUT_RESOLUTION = (1080, 1920)  # Width, Height (9:16 Vertical ratio)
BLUR_BACKGROUND = True  # True to use blurred background; False to center-crop

# Available dimension presets
DIMENSION_PRESETS = {
    "9:16 Vertical": {
        "resolution": (1080, 1920),
        "blur_background": True,
        "description": "YouTube Shorts, Instagram Reels, TikTok (9:16)"
    },
    "16:9 Landscape": {
        "resolution": (1920, 1080),
        "blur_background": False,  # Landscape typically doesn't need letterbox blur
        "description": "Standard widescreen YouTube Video (16:9)"
    },
    "1:1 Square": {
        "resolution": (1080, 1080),
        "blur_background": True,
        "description": "Instagram/Facebook Feed Square Post (1:1)"
    }
}

# Subtitle styling presets mapping to ASS formatting parameters
# Fields: Fontname, Fontsize, PrimaryColour, OutlineColour, Outline, Alignment, MarginV, Bold, MaxWords
SUBTITLE_PRESETS = {
    "viral_yellow": {
        "fontname": "Impact",
        "fontsize": 80,
        "primary_color": "yellow",
        "outline_color": "black",
        "outline": 6,
        "alignment": 2,       # Bottom center
        "margin_v": 450,       # Position slightly higher for viral shorts
        "bold": True,
        "max_words": 2,        # Punchy, fast-paced (1-2 words)
        "uppercase": True
    },
    "viral_cyan": {
        "fontname": "Trebuchet MS",
        "fontsize": 80,
        "primary_color": "cyan",
        "outline_color": "black",
        "outline": 6,
        "alignment": 2,
        "margin_v": 450,
        "bold": True,
        "max_words": 2,
        "uppercase": True
    },
    "classic_white": {
        "fontname": "Arial",
        "fontsize": 72,
        "primary_color": "white",
        "outline_color": "black",
        "outline": 4,
        "alignment": 2,
        "margin_v": 320,       # Standard bottom third
        "bold": True,
        "max_words": 4,        # Moderate length
        "uppercase": False
    },
    "minimal_dark": {
        "fontname": "Segoe UI",
        "fontsize": 64,
        "primary_color": "white",
        "outline_color": "black",
        "outline": 0,
        "alignment": 2,
        "margin_v": 200,
        "bold": False,
        "max_words": 5,
        "uppercase": False,
        # Background box helper (will generate standard ASS box border)
        "border_style": 3,     # Opaque box background
        "back_color": "&H80000000"  # Translucent black
    },
    "none": {
        "max_words": 0
    }
}

# whisper model size
# options: 'tiny', 'base', 'small', 'medium', 'large'
WHISPER_MODEL = "base"

# project directory structure
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TEMP_DIR = os.path.join(BASE_DIR, "temp")

def initialize_directories():
    """Create output and temporary directories if they do not exist."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(TEMP_DIR, exist_ok=True)

