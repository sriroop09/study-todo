"""Colours, fonts, spacing and light/dark palettes for the pastel theme."""

LIGHT = {
    "bg": "#FDF8F3", "sidebar": "#EDE7F6", "card": "#FFFFFF",
    "card_hover": "#F7F3FC",
    "border": "#EEE8F0", "accent": "#B8A9E8", "accent_hover": "#9F8FD9",
    "high": "#F7B7B7", "medium": "#FCE1A8", "low": "#BDE3C3",
    "info": "#B5D8F0", "success": "#A8D8B9", "overdue_bg": "#FDECEC",
    "overdue_text": "#D98080",
    "text": "#4A4458", "text_2": "#8A8494", "text_done": "#B9B4C2",
}

DARK = {
    "bg": "#24212E", "sidebar": "#2E2A3B", "card": "#353145",
    "card_hover": "#3D384F",
    "border": "#423D54", "accent": "#B8A9E8", "accent_hover": "#CBBFF0",
    "high": "#E8A0A0", "medium": "#E8CC8E", "low": "#A3CFAB",
    "info": "#9CC4E0", "success": "#A3CFAB", "overdue_bg": "#4A3238",
    "overdue_text": "#E8A0A0",
    "text": "#ECE8F4", "text_2": "#A9A3B6", "text_done": "#6E6880",
}

# Fills that sit behind text in the selected state, and the single chart hue.
LIGHT.update(selected="#B8A9E8", chart="#7F6BC4")
DARK.update(selected="#6A5C9C", chart="#9683D6")

# customtkinter takes (light, dark) pairs and switches them when the appearance changes
C = {name: (LIGHT[name], DARK[name]) for name in LIGHT}
INK = LIGHT["text"]     # text on pastel fills, which stay light in both modes

SUBJECT_COLOURS = {
    "rose": "#F7B7B7", "butter": "#FCE1A8", "mint": "#BDE3C3", "sky": "#B5D8F0",
    "lilac": "#D7C6F2", "pink": "#F9CBDF", "aqua": "#C8EBE6", "peach": "#FFD8BE",
}

FONT = "Segoe UI"
SIZES = {"title": 22, "section": 16, "body": 13, "caption": 11}
RADIUS = {"card": 14, "button": 10, "input": 8}
PAD = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24}

PRIORITIES = ("high", "medium", "low")
DATE_FMT = "%Y-%m-%d %H:%M"


def resolve(colour) -> str:
    """The single hex in use right now, for code that can't take a (light, dark) pair."""
    if isinstance(colour, str):
        return colour
    import customtkinter as ctk
    return colour[1 if ctk.get_appearance_mode() == "Dark" else 0]


def font(size: str = "body", weight: str = "normal", overstrike: bool = False):
    """Return a CTkFont. Must be called after the root window exists."""
    import customtkinter as ctk
    return ctk.CTkFont(family=FONT, size=SIZES[size], weight=weight, overstrike=overstrike)
