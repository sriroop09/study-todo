"""Design tokens and widget styles. Views take every colour and size from here."""
import glob

from config.paths import resource_path

# ---------- colours ----------
LIGHT = {
    "bg": "#FBF7F2", "sidebar": "#EFE9FA", "card": "#FFFFFF", "card_border": "#EEE8F0",
    "accent": "#B8A9E8", "accent_hover": "#A796E3", "accent_text": "#4B3A80",
    "on_accent": "#2F2A3B", "knob": "#2F2A3B", "undo_text": "#2E2650",
    "heading": "#2F2A3B", "body": "#3F3A4C", "secondary": "#6E6880", "muted": "#8A8494",
    "selected_bg": "#F7F3FE", "selected_border": "#C9BCEF", "soft": "#FBF9FE",
    "track": "#EFE9FA", "done_check": "#A8D8B9",
    "toast_bg": "#2F2A3B", "toast_text": "#FFFFFF", "toast_button": "#D7CCF6",
    "segment_on": "#B8A9E8",
    "nav_text": "#3F3A4C", "nav_hover": "#F6F3FC",
    "ring": "#CBBFEA", "ring_high": "#E9A3A3", "ring_high_tint": "#FDEEEE",
    "sub_done": "#A28BE6", "tick": "#FFFFFF",
    "streak_text": "#7A3A12", "bar_on": "#F5B48B", "bar_off": "#F3ECE6",
    "quick_border": "#E2D9F3", "done_row": "#F7F4FB", "dashed": "#D7C6F2",
    "focus_bg": "#EAF6EE", "focus_text": "#24572F", "focus_number": "#24572F",
    "exam_bg": "#FDEEEE", "exam_text": "#7A2E2E", "exam_number": "#7A2E2E",
    "note": "#3F3A4C", "seg_track": "#F5F1FB", "ring_track": "#F1ECF8",
}

# The design specifies light colours only; these keep the Dark appearance setting working.
DARK = {
    "bg": "#24212E", "sidebar": "#2E2A3B", "card": "#353145", "card_border": "#423D54",
    "accent": "#B8A9E8", "accent_hover": "#A796E3", "accent_text": "#D7CCF6",
    "on_accent": "#2F2A3B", "knob": "#F4F1FB", "undo_text": "#2E2650",
    "heading": "#F4F1FB", "body": "#ECE8F4", "secondary": "#B4AEC4", "muted": "#B0AABF",
    "selected_bg": "#403A55", "selected_border": "#8D7FC0", "soft": "#2E2A3B",
    "track": "#423D54", "done_check": "#A8D8B9",
    "toast_bg": "#4A4460", "toast_text": "#FFFFFF", "toast_button": "#D7CCF6",
    "segment_on": "#6A5C9C",
    "nav_text": "#DDD8EA", "nav_hover": "#3A354B",
    "ring": "#8D7FC0", "ring_high": "#E9A3A3", "ring_high_tint": "#4A3238",
    "sub_done": "#A28BE6", "tick": "#FFFFFF",
    "streak_text": "#F5B48B", "bar_on": "#F5B48B", "bar_off": "#4A4460",
    "quick_border": "#5A4F80", "done_row": "#2E2A3B", "dashed": "#6A5C9C",
    "focus_bg": "#26392F", "focus_text": "#A8D8B9", "focus_number": "#D8F0DE",
    "exam_bg": "#422E33", "exam_text": "#F0B4B4", "exam_number": "#FBDADA",
    "note": "#CDC8DA", "seg_track": "#2E2A3B", "ring_track": "#423D54",
}

# customtkinter takes (light, dark) pairs and switches them when the appearance changes
C = {name: (LIGHT[name], DARK[name]) for name in LIGHT}

def _pill(light_bg, light_text, dark_bg):
    """((bg), (text)) as (light, dark) pairs: in dark mode the pastel becomes the text."""
    return (light_bg, dark_bg), (light_text, light_bg)


PRIORITY_COLOURS = {
    "high": _pill("#FBDADA", "#7A2E2E", "#4F2F36"),
    "medium": _pill("#FCEBC4", "#6B4E0E", "#4A3D20"),
    "low": _pill("#D8F0DE", "#24572F", "#27432F"),
}

# (background, text, dot)
SUBJECT_STYLES = {
    "DSA": (*_pill("#ECE4FA", "#4B3A80", "#463B66"), "#A28BE6"),
    "OS": (*_pill("#DDEEFA", "#1F5275", "#243F55"), "#7FB6E3"),
    "Thermo": (*_pill("#FFE6D6", "#7A3A12", "#523626"), "#F2A67A"),
    "DBMS": (*_pill("#FBE1EC", "#7F2D52", "#4E2C3D"), "#E58CB2"),
    "Lab": (*_pill("#DAF2EE", "#22605A", "#21433F"), "#6CC2B5"),
}
# the colour stored with a subject is its dot colour
SUBJECT_COLOURS = {name: style[2] for name, style in SUBJECT_STYLES.items()}
# colours saved by earlier versions of the app
_OLD_COLOURS = {
    "#F7B7B7": "DBMS", "#FCE1A8": "Thermo", "#BDE3C3": "Lab", "#B5D8F0": "OS",
    "#D7C6F2": "DSA", "#F9CBDF": "DBMS", "#C8EBE6": "Lab", "#FFD8BE": "Thermo",
}


def subject_style(name: str, stored: str) -> tuple:
    """(background, text, dot): by subject name first, then by the stored colour."""
    for known, style in SUBJECT_STYLES.items():
        if known.lower() == name.lower():
            return style
    for style in SUBJECT_STYLES.values():
        if style[2] == stored.upper():
            return style
    return SUBJECT_STYLES[_OLD_COLOURS.get(stored.upper(), "DSA")]


# ---------- sizes ----------
# big cards, task cards, inputs; pills use pill(height)
RADIUS = {"sidebar": 28, "card": 26, "task": 20, "input": 16, "icon": 8,
          "button": 14, "summary": 22, "row": 18, "quick": 18, "sub_row": 12, "badge": 16, "toast": 16, "tile": 10, "brand_tile": 14, "square_check": 7}
SPACE = {
    "outer": 24, "column": 28, "section": 24, "main": 16, "task_gap": 10, "compact": 14, "card": 22, "task": 18, "list": 12,
    "xl": 16, "lg": 12, "md": 8, "sm": 4, "xs": 2, "hair": 1,
    "card_gap": 16, "summary_y": 18, "summary_x": 20, "task_y": 14, "task_x": 14,
    "quick_y": 12, "quick_x": 18, "row_y": 12, "row_x": 18, "sidebar_x": 16, "sidebar_y": 26, "pill_x": 11,
}
BORDER = {"thin": 1, "card": 1.5, "thick": 2}

SIZE = {
    "window": (1280, 800), "window_min": (1200, 760),
    "sidebar_w": 250, "detail_w": 360,
    "button_h": 46, "button_sm_h": 32, "nav_h": 46, "input_h": 42, "quick_add_h": 46,
    "pill_h": 24, "pill_text_h": 16, "chip_row_h": 4,
    "new_w": 140, "add_w": 100, "cancel_w": 100, "save_w": 110, "test_w": 140, "undo_w": 70,
    "menu_w": 140, "sort_w": 130, "time_w": 68, 
    "timer_start_w": 140, "timer_reset_w": 100,
    "round_check": 26, "square_check": 20, "outline": 2, "switch_w": 44,
    "icon_w": 36, "icon_sm_w": 28, "icon_h": 28, "actions_w": 88, "delete_slot": 28,
    "swatch": 34, "dot": 10, "percent_w": 48,
    "tile": 30, "brand_tile": 42, "brand_line_h": 24, "line_h": 16,
    "nav_icon_w": 22, "subject_h": 34, "subjects_h": 36, "bar_h": 6,
    "progress_h": 10, "notes_h": 84, "subtasks_h": 40,
    "wrap_title": 250, "wrap_detail": 280, "wrap_exam": 280, "wrap_empty": 380,
    "wrap_streak": 190, "empty_pad": 80,
    "search_w": 240, "search_h": 46, "search_entry_h": 30, "chip_h": 38,
    "add_task_w": 100, "add_task_h": 44, "summary_bar_h": 8, "title_h": 22, "meta_h": 24,
    "side_w": 80, "seg_h": 36, "ring": 176, "ring_w": 12, "toast_w": 360, "toast_h": 60,
    "wrap_toast": 230, "badge": 50, "days_h": 22, "unit_h": 12, "sub_row_h": 44,
    "sub_bar_h": 6, "scroll_w": 12, "gutter": 17, "confirm_wrap": 340, "compact_below": 850, "date_w": 150,
    "input_radius": 16, "menu_row": 32, "menu_min": 90, "menu_cell": 44, "chevron": 16, "empty_h": 116, "dash": 7, "dash_gap": 6,
}

# geometry strings for the popups
DIALOG = {"task": "480x690", "confirm": "400x200", "subject": "400x250", "exam": "400x300"}

# matplotlib figures: inches and points
CHART = {
    "dpi": 100, "width": 5.2, "height": 2.2, "row_height": 0.42, "row_extra": 0.3,
    "min_height": 1.6, "bar_h": 0.55, "bar_w": 0.5, "label_pad": 3,
    "room_x": 1.15, "room_y": 1.2,
}

PRIORITIES = ("high", "medium", "low")
DATE_FMT = "%Y-%m-%d %H:%M"


def pill(height: int) -> int:
    """Corner radius that makes a widget of this height fully round."""
    return height // 2


def resolve(colour) -> str:
    """The single hex in use right now, for code that can't take a (light, dark) pair."""
    if isinstance(colour, str):
        return colour
    import customtkinter as ctk
    return colour[1 if ctk.get_appearance_mode() == "Dark" else 0]


# ---------- fonts ----------
FAMILY = "Plus Jakarta Sans"
FALLBACK = "Segoe UI"

# role: (size in px, weight)
FONT_ROLES = {
    "h1": (32, "extrabold"),
    "h2": (20, "extrabold"),
    "number": (24, "extrabold"),
    "timer": (38, "extrabold"),
    "body": (15, "regular"),
    "body_bold": (15, "bold"),
    "meta": (12, "semibold"),
    "meta_lg": (13, "semibold"),
    "pill": (12, "bold"),
    "button": (15, "extrabold"),
    "brand": (18, "extrabold"),
    "tagline": (12, "regular"),
    "nav": (15, "bold"),
    "overline": (11, "bold"),
    "subject": (14, "semibold"),
    "count": (12, "regular"),
    "streak": (15, "extrabold"),
    "date": (14, "semibold"),
    "card_label": (13, "bold"),
    "chip": (13, "bold"),
    "empty_title": (17, "extrabold"),
    "empty_line": (14, "regular"),
    "task_title": (19, "extrabold"),
    "note": (14, "regular"),
    "days": (18, "extrabold"),
    "days_unit": (10, "bold"),
    "exam_name": (14, "extrabold"),
    "number_compact": (20, "extrabold"),
}

# weight: candidates of (family, tk weight), best first. Tk only knows normal and bold,
# so Windows exposes the other weights of a typeface as families of their own.
_FACES = {
    "regular": ((FAMILY, "normal"), (FALLBACK, "normal")),
    "semibold": ((f"{FAMILY} SemiBold", "normal"), (FAMILY, "normal"),
                 ("Segoe UI Semibold", "normal")),
    "bold": ((FAMILY, "bold"), (FALLBACK, "bold")),
    "extrabold": ((f"{FAMILY} ExtraBold", "normal"), (FAMILY, "bold"), (FALLBACK, "bold")),
}
_resolved: dict[str, tuple[str, str]] = {}


def font_files() -> list[str]:
    return glob.glob(resource_path("assets", "fonts", "*.ttf"))


def face(weight: str) -> tuple[str, str]:
    """(family, tk weight) that is really available. Needs the root window."""
    if not _resolved:
        from tkinter import font as tkfont

        import customtkinter as ctk
        for path in font_files():
            ctk.FontManager.load_font(path)
        for name, candidates in _FACES.items():
            # privately loaded fonts are not listed by families(), so ask what Tk matched
            _resolved[name] = next(
                (c for c in candidates
                 if tkfont.Font(family=c[0]).actual("family").lower() == c[0].lower()),
                candidates[-1])
    return _resolved[weight]


def font(role: str = "body", overstrike: bool = False):
    """Return a CTkFont. Must be called after the root window exists."""
    import customtkinter as ctk
    size, weight = FONT_ROLES[role]
    family, tk_weight = face(weight)
    return ctk.CTkFont(family=family, size=size, weight=tk_weight, overstrike=overstrike)


def tk_font(role: str, scale: float) -> tuple:
    """A font for plain tkinter widgets, which do not follow customtkinter's scaling."""
    size, weight = FONT_ROLES[role]
    family, tk_weight = face(weight)
    return family, -round(size * scale), tk_weight


def chart_font() -> str:
    """Make the bundled fonts known to matplotlib and name the family to use."""
    from matplotlib import font_manager
    files = font_files()
    for path in files:
        font_manager.fontManager.addfont(path)
    return FAMILY if files else FALLBACK


# ---------- widget styles (keyword arguments for customtkinter) ----------
def text(role: str = "body", colour: str = "body") -> dict:
    return dict(font=font(role), text_color=C[colour])


def ghost_button(height: int = SIZE["button_h"], role: str = "body",
                 colour: str = "secondary", hover: str = "track") -> dict:
    return dict(height=height, corner_radius=pill(height), fg_color="transparent",
                hover_color=C[hover], text_color=C[colour], font=font(role))


def icon_button(role: str = "body", colour: str = "secondary", hover: str = "track",
                height: int = SIZE["icon_h"]) -> dict:
    """A small square button. A full pill radius would force it wider than its slot."""
    return dict(ghost_button(height, role, colour, hover), corner_radius=RADIUS["icon"])


def input_style(fill: str = "card", border: str = "card_border") -> dict:
    return dict(corner_radius=RADIUS["input"], border_color=C[border], fg_color=C[fill],
                text_color=C["body"], font=font("body"))


def entry_style(fill: str = "card", border: str = "card_border",
                height: int = SIZE["input_h"]) -> dict:
    return dict(input_style(fill, border), height=height,
                placeholder_text_color=C["secondary"])


def menu_style(width: int = SIZE["menu_w"]) -> dict:
    return dict(width=width, height=SIZE["input_h"], corner_radius=RADIUS["input"],
                fg_color=C["soft"], button_color=C["accent"],
                button_hover_color=C["accent_hover"], text_color=C["body"], font=font("body"),
                dropdown_fg_color=C["card"], dropdown_hover_color=C["selected_bg"],
                dropdown_text_color=C["body"], dropdown_font=font("body"))


def segmented_style() -> dict:
    height = SIZE["button_h"]
    return dict(height=height, corner_radius=RADIUS["button"], font=font("meta_lg"),
                fg_color=C["track"], selected_color=C["segment_on"],
                selected_hover_color=C["segment_on"], unselected_color=C["track"],
                unselected_hover_color=C["selected_bg"],
                # one text colour serves both states, so it reads on either fill
                text_color=C["body"])


def scroll_style() -> dict:
    return dict(fg_color="transparent", scrollbar_button_color=C["track"],
                scrollbar_button_hover_color=C["accent"])


def date_style(scale: float) -> dict:
    """Options for tkcalendar's DateEntry, which takes single colours only."""
    colour = {name: resolve(pair) for name, pair in C.items()}
    return dict(
        date_pattern="yyyy-mm-dd", firstweekday="monday", borderwidth=0,
        font=tk_font("body", scale),
        background=colour["accent"], foreground=colour["on_accent"],
        headersbackground=colour["sidebar"], headersforeground=colour["heading"],
        selectbackground=colour["accent_hover"], selectforeground=colour["on_accent"],
        normalbackground=colour["card"], normalforeground=colour["body"],
        weekendbackground=colour["soft"], weekendforeground=colour["body"],
        othermonthbackground=colour["card"], othermonthforeground=colour["secondary"],
        othermonthwebackground=colour["soft"], othermonthweforeground=colour["secondary"],
        bordercolor=colour["card_border"])
