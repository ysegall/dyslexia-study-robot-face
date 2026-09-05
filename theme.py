# theme.py
"""
Centralized Theme & Palette Configuration
A high-contrast Red-on-White design system tailored for accessibility and UI clarity.
"""

# Core Palette: Clean White & Rich Reds
COLOR_BACKGROUND = (252, 252, 254)       # Pure crisp white background
COLOR_ROBOT_BG   = (252, 252, 254)       # Matching background for mouth/face canvas
COLOR_ROBOT_FACE = (211, 47, 47)         # Vivid crimson primary (eyes, mouth visemes)
COLOR_RED_PRIMARY = (211, 47, 47)        # Dominant brand red
COLOR_RED_HOVER   = (183, 28, 28)        # Deeper crimson on interaction
COLOR_RED_DARK    = (136, 14, 79)        # Rich dark red for dynamic face highlights/shadows
COLOR_RED_GLOW    = (211, 47, 47, 18)     # Soft translucent background ambient glow

# UI Elements & Progress Bar
COLOR_PROGRESS_BASE = (240, 230, 232)    # Subtle, warm off-white track background
COLOR_WHITE         = (255, 255, 255)    # Core white accents
COLOR_SHADOW        = (211, 47, 47, 30)    # Soft red ambient drop shadows

# Typography & Overlays
COLOR_TEXT_DARK  = (40, 10, 15)          # High-contrast deep burgundy text
COLOR_TEXT_LIGHT = (255, 255, 255)      # Pure white text on red controls
COLOR_TEXT_MUTED = (150, 70, 75)         # Muted crimson for secondary labels
COLOR_OVERLAY    = (255, 255, 255, 180)   # Clean translucent white pause/modal backdrop