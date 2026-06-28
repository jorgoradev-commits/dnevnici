"""Central theme configuration — colors, fonts, and shared style helpers.

Inspired by minimalist-skill + redesign-skill from Taste Skill.
Clean, professional light theme with a single HACCP-green accent.
"""

import ttkbootstrap as tb
from ttkbootstrap.constants import *

# ═══════════════════════════════════════════════════
#  COLOUR PALETTE
# ═══════════════════════════════════════════════════

# Brand
PRIMARY = "#1B3A4B"        # deep marine blue — trustworthy, professional
PRIMARY_HOVER = "#2C5F7C"  # lighter for hover states
PRIMARY_DIM = "#0F2634"    # darkest for sidebar

# Accent (HACCP green — food safety)
ACCENT = "#2E7D32"
ACCENT_HOVER = "#388E3C"
ACCENT_LIGHT = "#E8F5E9"
ACCENT_MUTED = "#A5D6A7"

# Surfaces
SURFACE = "#FFFFFF"        # card / panel backgrounds
SURFACE_ALT = "#F3F4F6"    # alternate / hover
SURFACE_DIM = "#E5E7EB"    # pressed / disabled
BG = "#F8F9FA"             # page background

# Borders
BORDER = "#D1D5DB"
BORDER_LIGHT = "#E5E7EB"

# Text
TEXT = "#111827"           # primary text (near-black)
TEXT_SECONDARY = "#6B7280" # secondary / muted
TEXT_DISABLED = "#9CA3AF"  # disabled / placeholder

# Sidebar
SIDEBAR_BG = PRIMARY_DIM
SIDEBAR_FG = "#D6E4ED"
SIDEBAR_ACTIVE_BG = ACCENT
SIDEBAR_ACTIVE_FG = "#FFFFFF"
SIDEBAR_HOVER_BG = "#1A3D52"

# Dashboard cards — single accent family (was 7 different colours)
CARD_COLORS = [
    {"bg": SURFACE, "fg": ACCENT, "highlight": ACCENT},       # 1. base
    {"bg": SURFACE, "fg": PRIMARY, "highlight": PRIMARY},     # 2. brand
    {"bg": SURFACE, "fg": ACCENT, "highlight": ACCENT_LIGHT}, # 3.
    {"bg": SURFACE, "fg": PRIMARY, "highlight": BORDER_LIGHT},# 4.
    {"bg": SURFACE, "fg": ACCENT, "highlight": ACCENT},       # 5.
    {"bg": SURFACE, "fg": PRIMARY, "highlight": PRIMARY},     # 6.
    {"bg": SURFACE, "fg": ACCENT, "highlight": ACCENT},       # 7.
]

# ═══════════════════════════════════════════════════
#  TYPOGRAPHY
# ═══════════════════════════════════════════════════

FONT_FAMILY = "Segoe UI"
FONT_XS = 9
FONT_SM = 10
FONT_MD = 12
FONT_LG = 14
FONT_XL = 18
FONT_XXL = 24

# ═══════════════════════════════════════════════════
#  STYLE HELPERS
# ═══════════════════════════════════════════════════

def apply_root_style(root: tb.Window) -> tb.Style:
    """Configure styles on the given ttkbootstrap window.
    Call once at startup after the Window is created.
    """
    style = tb.Style()

    # ── Global font ──
    style.configure(".", font=(FONT_FAMILY, FONT_MD))

    # ── Sidebar ──
    style.configure(
        "Sidebar.TButton",
        font=(FONT_FAMILY, FONT_SM),
        padding=(14, 10),
        anchor="w",
    )
    style.map(
        "Sidebar.TButton",
        foreground=[("active", SIDEBAR_FG)],
    )

    # ── Treeview ──
    style.configure("Treeview", font=(FONT_FAMILY, FONT_SM), rowheight=30)
    style.configure("Treeview.Heading", font=(FONT_FAMILY, FONT_SM, "bold"))

    # ── Notebook tabs ──
    style.configure("TNotebook.Tab", font=(FONT_FAMILY, FONT_SM))

    # ─‑ Accent button ─‑
    style.configure(
        "Accent.TButton",
        font=(FONT_FAMILY, FONT_SM, "bold"),
        background=ACCENT,
        foreground="#FFFFFF",
        padding=(16, 10),
    )

    return style
