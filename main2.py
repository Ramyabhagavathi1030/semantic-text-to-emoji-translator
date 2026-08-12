import os
import json
import queue
from predictor_new import predict_emojis
from tkinter import *
from tkinter import messagebox, colorchooser
from PIL import Image, ImageTk, ImageOps

# Thread-safe queue for background → main thread communication
_result_queue = queue.Queue()

# ================= THEME — LIGHT BACKGROUND =================
BG_LIGHT    = "#F0F4F8"   # page background (light)
BG_WHITE    = "#FFFFFF"   # card white
BG_SIDEBAR  = "#1A2340"   # dark navy sidebar
ACCENT      = "#25D366"   # WhatsApp green
ACCENT2     = "#128C7E"   # WhatsApp teal
ACCENT_DARK = "#075E54"   # deep teal
TEXT_DARK   = "#1A2340"   # main text on light bg
TEXT_MID    = "#4A5568"   # subtitle
TEXT_LIGHT  = "#718096"   # hint
TEXT_WHITE  = "#FFFFFF"
BORDER      = "#CBD5E0"
CARD_BG     = "#FFFFFF"
CARD_ALT    = "#EBF8F3"   # very light green tint
DANGER      = "#E53E3E"
FONT_BTN    = ("Segoe UI", 13, "bold")
FONT_EMOJI  = ("Segoe UI Emoji", 22)

# ================= MAIN WINDOW =================
root = Tk()
root.title("Semantic Text To Emoji Translator")
root.configure(bg=BG_LIGHT)
root.state("zoomed")
root.minsize(1200, 700)

# ================= GLOBAL STATE =================
_bg_photo    = None
_logo_left   = None
_logo_right  = None
_logged_user = {"name": ""}

HISTORY_DIR = "history"

def _history_file():
    """Returns history/ramya.txt for current user."""
    uname = _logged_user.get("name","") or "default"
    os.makedirs(HISTORY_DIR, exist_ok=True)
    return os.path.join(HISTORY_DIR, f"{uname.lower()}.txt")

# ================= SETTINGS (per-user, saved to settings/<username>.json) =================
# Each user gets their own settings file inside a settings/ folder.
# e.g. settings/ramya.json, settings/ravi.json
# On login, that user's settings are loaded automatically.
# On logout, settings reset to default so the next user starts fresh.

SETTINGS_DIR = "settings"

DEFAULT_SETTINGS = {
    "theme":        "light",
    "accent":       "#25D366",
    "num_results":  3,
    "display_name": "",
}

SETTINGS = DEFAULT_SETTINGS.copy()

def _settings_file():
    """Return path like  settings/ramya.json  for the current logged-in user."""
    uname = _logged_user.get("name", "") or "default"
    os.makedirs(SETTINGS_DIR, exist_ok=True)
    return os.path.join(SETTINGS_DIR, f"{uname.lower()}.json")

def load_settings():
    """Load settings for the currently logged-in user."""
    global SETTINGS
    SETTINGS = DEFAULT_SETTINGS.copy()   # always start from default
    try:
        with open(_settings_file(), "r") as f:
            saved = json.load(f)
        SETTINGS.update(saved)
    except Exception:
        pass   # first login — no file yet, defaults are fine
    apply_theme()

def save_settings():
    """Save current settings to this user's own JSON file."""
    try:
        with open(_settings_file(), "w") as f:
            json.dump(SETTINGS, f, indent=2)
    except Exception:
        pass

def reset_user_settings():
    """Called on logout — wipes in-memory settings back to default."""
    global SETTINGS
    SETTINGS = DEFAULT_SETTINGS.copy()
    apply_theme()

def apply_theme():
    """Update all colour constants based on current SETTINGS."""
    global BG_LIGHT, BG_WHITE, ACCENT, ACCENT2, ACCENT_DARK
    global TEXT_DARK, TEXT_MID, TEXT_LIGHT, BORDER, CARD_ALT
    global FONT_BTN, FONT_EMOJI

    ACCENT      = SETTINGS["accent"]
    # Darken accent by ~20% for ACCENT2 and ACCENT_DARK
    def darken(hex_color, factor):
        h = hex_color.lstrip("#")
        r,g,b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
        r,g,b = int(r*factor), int(g*factor), int(b*factor)
        return f"#{r:02x}{g:02x}{b:02x}"
    ACCENT2     = darken(ACCENT, 0.75)
    ACCENT_DARK = darken(ACCENT, 0.55)

    if SETTINGS["theme"] == "dark":
        BG_LIGHT  = "#0A0F1E"
        BG_WHITE  = "#111827"
        TEXT_DARK = "#E8ECEF"
        TEXT_MID  = "#8A9BB0"
        TEXT_LIGHT= "#5A6A7A"
        BORDER    = "#1F2D3D"
        CARD_ALT  = "#151E2D"
    else:
        BG_LIGHT  = "#F0F4F8"
        BG_WHITE  = "#FFFFFF"
        TEXT_DARK = "#1A2340"
        TEXT_MID  = "#4A5568"
        TEXT_LIGHT= "#718096"
        BORDER    = "#CBD5E0"
        CARD_ALT  = "#EBF8F3"

    FONT_BTN   = ("Segoe UI", 13, "bold")
    FONT_EMOJI = ("Segoe UI Emoji", 22)

# Settings are loaded per-user on login, not at startup
# apply_theme() runs once here just to initialise colour variables
apply_theme()

# ================= HELPERS =================
def clear_screen():
    for w in root.winfo_children():
        w.destroy()

def clean_logo(path, size):
    try:
        img = Image.open(path).convert("RGBA")
        img = ImageOps.contain(img, size)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None

def set_background(parent=None):
    """Tile the background image on a widget (defaults to root)."""
    global _bg_photo
    target = parent or root
    try:
        bg_img = Image.open("assets/background.png")
        bg_img = bg_img.resize((root.winfo_screenwidth(), root.winfo_screenheight()))
        _bg_photo = ImageTk.PhotoImage(bg_img)
        lbl = Label(target, image=_bg_photo)
        lbl.place(x=0, y=0, relwidth=1, relheight=1)
        lbl.lower()
    except Exception:
        target.configure(bg=BG_LIGHT)

def make_button(parent, text, command, bg=ACCENT, fg="white", width=None, pady=10):
    kw = dict(text=text, font=("Segoe UI", 13, "bold"), bg=bg, fg=fg,
              activebackground=ACCENT_DARK if bg == ACCENT else "#2D3748",
              activeforeground="white", pady=pady, bd=0,
              cursor="hand2", relief=FLAT, command=command)
    if width:
        kw["width"] = width
    btn = Button(parent, **kw)
    def on_enter(e): btn.config(bg=ACCENT_DARK if bg == ACCENT else "#2D3748")
    def on_leave(e): btn.config(bg=bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn

# ================= SIDEBAR =================
def make_sidebar(active_page=""):
    sidebar = Frame(root, bg=BG_SIDEBAR, width=260)
    sidebar.pack(side=LEFT, fill=Y)
    sidebar.pack_propagate(False)

    # Brand
    brand = Frame(sidebar, bg=BG_SIDEBAR)
    brand.pack(fill=X, pady=(28, 4), padx=18)
    Frame(brand, bg=ACCENT, width=5, height=34).pack(side=LEFT, padx=(0, 10))
    Label(brand, text="Emoji AI", font=("Segoe UI", 15, "bold"),
          fg=TEXT_WHITE, bg=BG_SIDEBAR).pack(side=LEFT)

    Label(sidebar, text="NAVIGATION", font=("Segoe UI", 9, "bold"),
          fg="#5A6A8A", bg=BG_SIDEBAR).pack(anchor=W, padx=22, pady=(14, 4))
    Frame(sidebar, bg="#2D3A55", height=1).pack(fill=X, padx=14, pady=(0, 8))

    menu_items = [
        ("🏠", "Home",       show_dashboard),
        ("🤖", "Prediction", show_prediction),
        ("📜", "History",    show_history),
        ("📊", "Graph",      show_graph),
        ("ℹ",  "About",      show_about),
        ("⚙️", "Settings",   show_settings),
        ("🚪", "Logout",     show_welcome),
    ]

    for icon, label, cmd in menu_items:
        active = label == active_page
        row_bg = ACCENT2 if active else BG_SIDEBAR
        row = Frame(sidebar, bg=row_bg, cursor="hand2")
        row.pack(fill=X, padx=10, pady=2)
        if active:
            Frame(row, bg=ACCENT, width=4, height=44).pack(side=LEFT)
        _em_1 = _make_emoji_label(row, icon, 22, row_bg)
        _em_1.pack(side=LEFT, padx=(8, 4), pady=11)
        Label(row, text=label, font=("Segoe UI", 13, "bold" if active else "normal"),
              fg=TEXT_WHITE if active else "#A0AEC0", bg=row_bg).pack(side=LEFT)

        def _hover(r, c, a, rb=row_bg):
            def enter(e):
                if not a:
                    r.config(bg="#253454")
                    for ch in r.winfo_children(): ch.config(bg="#253454")
            def leave(e):
                if not a:
                    r.config(bg=rb)
                    for ch in r.winfo_children(): ch.config(bg=rb)
            r.bind("<Button-1>", lambda e: c())
            for ch in r.winfo_children():
                ch.bind("<Button-1>", lambda e, _c=c: _c())
                ch.bind("<Enter>", enter)
                ch.bind("<Leave>", leave)
            r.bind("<Enter>", enter)
            r.bind("<Leave>", leave)
        _hover(row, cmd, active)

    # User name at bottom
    if _logged_user["name"]:
        Frame(sidebar, bg="#2D3A55", height=1).pack(fill=X, padx=14, side=BOTTOM, pady=(0, 4))
        _urow = Frame(sidebar, bg=BG_SIDEBAR)
        _urow.pack(side=BOTTOM, pady=(0, 6))
        _em_2 = _make_emoji_label(_urow, "👤", 16, BG_SIDEBAR)
        _em_2.pack(side=LEFT, padx=(6, 3))
        Label(_urow, text=_logged_user['name'], font=("Segoe UI", 11),
              fg="#A0AEC0", bg=BG_SIDEBAR).pack(side=LEFT)


    return sidebar

# ================= MAIN CONTENT CARD =================
def make_main_card(x=270, y=20, w=None, h=None):
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    cw = w or (sw - x - 20)
    ch = h or (sh - y - 40)
    outer = Frame(root, bg=ACCENT, padx=1, pady=1)
    outer.place(x=x, y=y, width=cw, height=ch)
    inner = Frame(outer, bg=BG_WHITE)
    inner.pack(fill=BOTH, expand=True)
    return inner, cw, ch

def _fs(delta=0, bold=False):
    """Return a Segoe UI font tuple."""
    size = 13 + delta
    return ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)

def _fe(delta=0):
    """Return a Segoe UI Emoji font tuple."""
    return ("Segoe UI Emoji", 13 + delta)




# ================= COLOUR EMOJI ENGINE =================
# Uses PIL embedded_color to render NotoColorEmoji (Linux) or seguiemj (Windows).
# Pure PIL — no fonttools, no internet, no threads, works 100% offline.
# Fixes: proper canvas size to prevent cropping, PIL color parsing to handle
# named colors like 'white'/'black' (fixes black-image bug on dark pages).

import os as _os, re as _re_em

# ── Twemoji PNG emoji engine ──────────────────────────────────────────────────
# Downloads each emoji PNG once from jsDelivr CDN into emoji_cache/ on first
# use, then works 100% offline forever from the local cache.
_TWEMOJI_BASE   = "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/"
_EMOJI_CACHE_DIR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "emoji_cache")
_os.makedirs(_EMOJI_CACHE_DIR, exist_ok=True)

_emoji_photo_cache: dict = {}

_EMOJI_RE = _re_em.compile(
    r"[\U0001F300-\U0001F9FF"
    r"\U00002600-\U000027BF"
    r"\U0001FA00-\U0001FA9F"
    r"\U0001F1E0-\U0001F1FF"
    r"\u2300-\u23FF"
    r"\u2700-\u27BF]+",
    flags=_re_em.UNICODE,
)

def _emoji_to_filename(char: str) -> str:
    codepoints = [f"{ord(c):x}" for c in char if ord(c) != 0xFE0F]
    return "-".join(codepoints) + ".png"

def _bg_to_rgb(bg: str):
    try:
        probe = Image.new("RGB", (1, 1), bg)
        return probe.getpixel((0, 0))
    except Exception:
        return (255, 255, 255)

def _load_twemoji_png(char: str):
    filename   = _emoji_to_filename(char)
    cache_path = _os.path.join(_EMOJI_CACHE_DIR, filename)
    if _os.path.exists(cache_path):
        try:
            return Image.open(cache_path).convert("RGBA")
        except Exception:
            pass   # corrupted cache file — will try to re-download below
    try:
        import urllib.request as _urlreq
        # 3-second timeout so a bad network never hangs the UI
        opener = _urlreq.build_opener()
        opener.addheaders = [("User-Agent", "Mozilla/5.0")]
        _urlreq.install_opener(opener)
        req = _urlreq.Request(_TWEMOJI_BASE + filename)
        with _urlreq.urlopen(req, timeout=3) as resp:
            data = resp.read()
        with open(cache_path, "wb") as f:
            f.write(data)
        return Image.open(cache_path).convert("RGBA")
    except Exception:
        pass   # network unavailable or emoji not found — silently use text fallback
    # Try the base character (strip ZWJ / variation selectors) once more
    if len(char) > 1:
        try:
            return _load_twemoji_png(char[0])
        except Exception:
            pass
    return None   # caller will render as plain text — no crash

def _render_emoji_photo(char: str, size: int, bg: str = "#FFFFFF"):
    key = f"{char}|{size}|{bg}"
    if key in _emoji_photo_cache:
        return _emoji_photo_cache[key]
    photo = None
    try:
        # Use only the on-disk cache — never block the UI with a network call.
        # Background thread pre-warms the cache before this is ever called.
        filename   = _emoji_to_filename(char)
        cache_path = _os.path.join(_EMOJI_CACHE_DIR, filename)
        if _os.path.exists(cache_path):
            img = Image.open(cache_path).convert("RGBA")
            img    = img.resize((size, size), Image.LANCZOS)
            bg_rgb = _bg_to_rgb(bg)
            bg_img = Image.new("RGBA", (size, size), bg_rgb + (255,))
            bg_img.paste(img, (0, 0), img)
            photo  = ImageTk.PhotoImage(bg_img.convert("RGB"))
    except Exception:
        photo = None
    _emoji_photo_cache[key] = photo
    return photo


def _make_emoji_label(parent, char: str, size: int, bg: str, **kw) -> "Label":
    """Label with a full-colour emoji image; falls back to Segoe UI Emoji text."""
    photo = _render_emoji_photo(char, size, bg)
    if photo:
        lbl = Label(parent, image=photo, bg=bg, width=size, height=size, **kw)
        lbl.image = photo
    else:
        font_pt = max(10, int(size * 0.8))
        # Pick a visible foreground: light bg -> dark text, dark bg -> white text
        try:
            h = bg.lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            luminance = 0.299*r + 0.587*g + 0.114*b
            fallback_fg = TEXT_DARK if luminance > 128 else TEXT_WHITE
        except Exception:
            fallback_fg = TEXT_DARK
        lbl = Label(parent, text=char,
                    font=("Segoe UI Emoji", font_pt),
                    bg=bg, fg=fallback_fg, **kw)
    return lbl


# ================= EMOJI ROW / LABEL =================
class EmojiRow(Frame):
    def __init__(self, parent, emoji_list, size=28, bg=BG_WHITE, **kw):
        super().__init__(parent, bg=bg, **kw)
        for em in emoji_list:
            _em_3 = _make_emoji_label(self, em, size, bg)
            _em_3.pack(side=LEFT, padx=3)

class EmojiLabel(Label):
    """Full-colour emoji label; drop-in replacement for plain emoji Label."""
    def __init__(self, parent, emoji_char, size=28, bg=BG_WHITE, **kw):
        photo = _render_emoji_photo(emoji_char, size, bg)
        if photo:
            super().__init__(parent, image=photo, bg=bg,
                             width=size, height=size, **kw)
            self.image = photo
        else:
            font_pt = max(10, int(size * 0.8))
            super().__init__(parent, text=emoji_char,
                             font=("Segoe UI Emoji", font_pt),
                             bg=bg, fg=TEXT_DARK, **kw)


# ================= SETTINGS PAGE =================
def show_settings():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("Settings")
    main, cw, ch = make_main_card()

    # ── Header ───────────────────────────────────────────────
    hdr = Frame(main, bg=ACCENT_DARK, height=90)
    hdr.pack(fill=X)
    hdr.pack_propagate(False)
    Label(hdr, text="⚙️  Settings",
          font=("Segoe UI Emoji", 22, "bold"),
          fg="white", bg=ACCENT_DARK).pack(side=LEFT, padx=30, pady=20)
    uname = SETTINGS["display_name"] or _logged_user["name"] or "User"
    Label(hdr, text=f"👤  {uname}",
          font=("Segoe UI Emoji", 12),
          fg="#A8D8C8", bg=ACCENT_DARK).pack(side=RIGHT, padx=30)

    # ── Scrollable body ──────────────────────────────────────
    outer = Frame(main, bg=BG_WHITE)
    outer.pack(fill=BOTH, expand=True)
    canvas    = Canvas(outer, bg=BG_WHITE, highlightthickness=0)
    scrollbar = Scrollbar(outer, orient=VERTICAL, command=canvas.yview)
    sf = Frame(canvas, bg=BG_WHITE)
    sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=sf, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

    def section_card(icon, title, subtitle=""):
        """A full-width section card with icon and title."""
        card = Frame(sf, bg=BG_WHITE)
        card.pack(fill=X, padx=40, pady=(18, 4))
        # Left coloured bar
        Frame(card, bg=ACCENT, width=4).pack(side=LEFT, fill=Y)
        inner = Frame(card, bg=BG_WHITE)
        inner.pack(side=LEFT, fill=X, expand=True, padx=14, pady=10)
        Label(inner, text=f"{icon}  {title}",
              font=("Segoe UI Emoji", 14, "bold"),
              fg=TEXT_DARK, bg=BG_WHITE).pack(anchor=W)
        if subtitle:
            Label(inner, text=subtitle,
                  font=("Segoe UI", 10),
                  fg=TEXT_LIGHT, bg=BG_WHITE).pack(anchor=W)
        Frame(sf, bg=BORDER, height=1).pack(fill=X, padx=40, pady=(0, 6))

    def setting_row(label_text, hint=""):
        """Returns a row frame with label on left."""
        row = Frame(sf, bg=BG_WHITE)
        row.pack(fill=X, padx=56, pady=6)
        lbl_frame = Frame(row, bg=BG_WHITE)
        lbl_frame.pack(side=LEFT)
        Label(lbl_frame, text=label_text,
              font=("Segoe UI", 12, "bold"),
              fg=TEXT_DARK, bg=BG_WHITE, width=20, anchor=W).pack(anchor=W)
        if hint:
            Label(lbl_frame, text=hint,
                  font=("Segoe UI", 9),
                  fg=TEXT_LIGHT, bg=BG_WHITE, width=20, anchor=W).pack(anchor=W)
        ctrl = Frame(row, bg=BG_WHITE)
        ctrl.pack(side=LEFT, padx=10)
        return ctrl

    def toggle_btn(parent, text, selected, command):
        bg = ACCENT if selected else "#EDF2F7"
        fg = "white" if selected else TEXT_DARK
        b = Button(parent, text=text, font=("Segoe UI", 11),
                   bg=bg, fg=fg, relief=FLAT,
                   padx=16, pady=7, cursor="hand2", command=command,
                   activebackground=ACCENT_DARK, activeforeground="white")
        b.pack(side=LEFT, padx=3)
        return b

    # ════════════════════════════════════════════════════════
    # SECTION 1 — APPEARANCE
    # ════════════════════════════════════════════════════════
    section_card("🎨", "Appearance", "Customize how the app looks")

    # Theme
    ctrl1 = setting_row("Theme", "Light or dark mode")
    def set_theme(val):
        SETTINGS["theme"] = val
        apply_theme(); save_settings(); show_settings()
    for val, lbl in [("light","☀️  Light"), ("dark","🌙  Dark")]:
        toggle_btn(ctrl1, lbl, SETTINGS["theme"]==val, lambda v=val: set_theme(v))

    # Accent colour
    ctrl2 = setting_row("Accent Colour", "Pick your favourite colour")
    preset_colors = [
        ("#25D366","Green"), ("#3B82F6","Blue"), ("#8B5CF6","Purple"),
        ("#F59E0B","Orange"), ("#EF4444","Red"), ("#EC4899","Pink"),
    ]
    def set_accent(c):
        SETTINGS["accent"] = c
        apply_theme(); save_settings(); show_settings()
    def pick_custom():
        result = colorchooser.askcolor(title="Pick Colour", color=SETTINGS["accent"])
        if result and result[1]: set_accent(result[1])
    for hex_c, name in preset_colors:
        selected = SETTINGS["accent"].lower() == hex_c.lower()
        wrapper = Frame(ctrl2, bg=ACCENT_DARK if selected else BG_WHITE,
                        padx=2, pady=2)
        wrapper.pack(side=LEFT, padx=2)
        Button(wrapper, bg=hex_c, width=2, height=1, relief=FLAT,
               cursor="hand2",
               command=lambda c=hex_c: set_accent(c)).pack()
    Button(ctrl2, text="Custom…", font=("Segoe UI", 10),
           bg="#EDF2F7", fg=TEXT_DARK, relief=FLAT,
           padx=10, pady=5, cursor="hand2",
           command=pick_custom).pack(side=LEFT, padx=8)



    # ════════════════════════════════════════════════════════
    # SECTION 2 — PREDICTION
    # ════════════════════════════════════════════════════════
    section_card("🤖", "Prediction", "Control how predictions work")

    ctrl4 = setting_row("Results to Show", "How many emoji suggestions")
    def set_num(val):
        SETTINGS["num_results"] = val
        save_settings(); show_settings()
    for n in [1, 2, 3]:
        toggle_btn(ctrl4, f"  {n}  ", SETTINGS["num_results"]==n, lambda v=n: set_num(v))
    Label(ctrl4, text="suggestions per prediction",
          font=("Segoe UI", 11), fg=TEXT_MID, bg=BG_WHITE).pack(side=LEFT, padx=10)

    # ════════════════════════════════════════════════════════
    # SECTION 3 — ACCOUNT
    # ════════════════════════════════════════════════════════
    section_card("👤", "Account", "Manage your profile and password")

    # Display name
    ctrl5 = setting_row("Display Name", "Shown in sidebar and pages")
    name_var = StringVar(value=SETTINGS["display_name"] or _logged_user["name"])
    name_e = Entry(ctrl5, textvariable=name_var,
                   font=("Segoe UI", 12),
                   bg="#EDF2F7", fg=TEXT_DARK,
                   relief=FLAT, width=20,
                   insertbackground=TEXT_DARK)
    name_e.pack(side=LEFT, ipady=8)
    Frame(ctrl5, bg=ACCENT, height=2, width=160).pack(side=LEFT, anchor=S)

    def save_name():
        val = name_var.get().strip()
        if not val:
            messagebox.showerror("Error", "Name cannot be empty"); return
        SETTINGS["display_name"] = val
        _logged_user["name"] = val
        save_settings()
        messagebox.showinfo("Saved", f"Display name updated to  '{val}'")
        show_settings()

    make_button(ctrl5, "Save", save_name, width=8).pack(side=LEFT, padx=10, ipady=3)

    # Change password — in a nice card
    pw_card = Frame(sf, bg="#F7FAFC",
                    highlightbackground=BORDER, highlightthickness=1)
    pw_card.pack(fill=X, padx=56, pady=(10, 4))

    Label(pw_card, text="🔑  Change Password",
          font=("Segoe UI Emoji", 12, "bold"),
          fg=TEXT_DARK, bg="#F7FAFC").pack(anchor=W, padx=16, pady=(12, 6))

    pw_row = Frame(pw_card, bg="#F7FAFC")
    pw_row.pack(fill=X, padx=16, pady=(0, 12))

    old_pass = new_pass = conf_pass = None
    entries = []
    for lbl_text in ["Current Password", "New Password", "Confirm New Password"]:
        col = Frame(pw_row, bg="#F7FAFC")
        col.pack(side=LEFT, padx=(0, 16))
        Label(col, text=lbl_text, font=("Segoe UI", 9),
              fg=TEXT_LIGHT, bg="#F7FAFC").pack(anchor=W)
        e = Entry(col, font=("Segoe UI", 12), show="●",
                  bg="#EDF2F7", fg=TEXT_DARK,
                  relief=FLAT, width=16, insertbackground=TEXT_DARK)
        e.pack(ipady=7)
        Frame(col, bg=ACCENT, height=2).pack(fill=X)
        entries.append(e)
    old_pass, new_pass, conf_pass = entries

    def change_password():
        op = old_pass.get().strip()
        np = new_pass.get().strip()
        cp = conf_pass.get().strip()
        uname = _logged_user["name"]
        if not all([op, np, cp]):
            messagebox.showerror("Error", "All fields required"); return
        if np != cp:
            messagebox.showerror("Error", "New passwords do not match"); return
        if not os.path.exists("users.txt"):
            messagebox.showerror("Error", "User file not found"); return
        with open("users.txt", "r", encoding="utf-8") as f:
            users = f.readlines()
        updated = []; found = False
        for user in users:
            if not user.strip(): continue
            try:
                su, sp = user.strip().split(",", 1)
                if su == uname:
                    if sp != op:
                        messagebox.showerror("Error", "Current password incorrect")
                        return
                    updated.append(f"{su},{np}\n"); found = True
                else:
                    updated.append(user)
            except ValueError:
                updated.append(user)
        if not found:
            messagebox.showerror("Error", "User not found"); return
        with open("users.txt", "w", encoding="utf-8") as f:
            f.writelines(updated)
        messagebox.showinfo("Success", "Password changed!")
        for e in entries: e.delete(0, END)

    make_button(pw_row, "Change Password", change_password,
                width=18).pack(side=LEFT, padx=4, ipady=4)

    # ════════════════════════════════════════════════════════
    # RESET BUTTON
    # ════════════════════════════════════════════════════════
    Frame(sf, bg=BORDER, height=1).pack(fill=X, padx=40, pady=20)

    reset_row = Frame(sf, bg=BG_WHITE)
    reset_row.pack(padx=56, pady=(0, 24), anchor=W)
    Label(reset_row, text="Reset all settings back to default values.",
          font=("Segoe UI", 11), fg=TEXT_LIGHT, bg=BG_WHITE).pack(anchor=W, pady=(0, 8))

    def reset_all():
        if messagebox.askyesno("Reset", "Reset all settings to default?"):
            SETTINGS.update(DEFAULT_SETTINGS)
            apply_theme(); save_settings()
            messagebox.showinfo("Reset", "Settings restored to default.")
            show_settings()

    make_button(reset_row, "  ↺  Reset to Default  ",
                reset_all, bg=DANGER, width=26).pack(anchor=W, ipady=4)

    # Bottom spacer so reset button is never clipped
    Frame(sf, bg=BG_WHITE, height=40).pack()

# ================= WELCOME PAGE =================
def show_welcome():
    reset_user_settings()   # clear previous user settings on logout
    _logged_user["name"] = ""
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()

    global _logo_left, _logo_right
    _logo_left  = clean_logo("assets/logo2.png", (80, 80))
    _logo_right = clean_logo("assets/logo1.png", (80, 80))

    # ── College header bar ──
    hdr = Frame(root, bg="#FFFFFF", height=100)
    hdr.place(x=0, y=0, relwidth=1)
    hdr.pack_propagate(False)

    # Left logo
    if _logo_left:
        Label(hdr, image=_logo_left, bg="#FFFFFF").place(x=24, y=10)

    # Right logo
    if _logo_right:
        rw = root.winfo_screenwidth()
        Label(hdr, image=_logo_right, bg="#FFFFFF").place(x=rw - 110, y=10)

    # College text centred
    mid = Frame(hdr, bg="#FFFFFF")
    mid.place(relx=0.5, rely=0.5, anchor=CENTER)
    Label(mid, text="GAYATRI VIDYA PARISHAD COLLEGE FOR DEGREE AND PG COURSES (A)",
          font=("Segoe UI", 14, "bold"), fg=ACCENT_DARK, bg="#FFFFFF").pack()
    Label(mid, text="Department of Computer Applications",
          font=("Segoe UI", 12), fg=TEXT_MID, bg="#FFFFFF").pack()

    # ── Left content panel ──
    left = Frame(root, bg="#FFFFFF",
                 highlightbackground=BORDER, highlightthickness=1)
    left.place(x=60, y=120, width=560, relheight=0.72)

    Frame(left, bg=ACCENT, height=5).pack(fill=X)

    Label(left, text="SEMANTIC TEXT\nTO EMOJI\nTRANSLATOR",
          font=("Segoe UI", 42, "bold"), fg=TEXT_DARK,
          bg="#FFFFFF", justify=LEFT).pack(anchor=W, padx=36, pady=(28, 0))
    
    # re-colour "TO EMOJI" — just embed it in the main label above actually
    Label(left,
          text="AI-powered NLP  ·  Semantic Analysis  ·  Smart Emoji Matching",
          font=("Segoe UI", 12), fg=TEXT_MID, bg="#FFFFFF",
          justify=LEFT).pack(anchor=W, padx=36, pady=(10, 24))

    btn = make_button(left, "  GET STARTED  →", show_login, width=24)
    btn.pack(anchor=W, padx=36, ipady=5)

    # Project info box inside left panel
    info = Frame(left, bg=CARD_ALT, highlightbackground=BORDER, highlightthickness=1)
    info.pack(fill=X, padx=36, pady=(24, 28))

    li = Frame(info, bg=CARD_ALT)
    li.pack(side=LEFT, padx=20, pady=14)
    Label(li, text="PROJECT GUIDE", font=("Segoe UI", 9, "bold"),
          fg=ACCENT_DARK, bg=CARD_ALT).pack(anchor=W)
    Label(li, text="Dr. P. Srinivasa Rao", font=("Segoe UI", 12, "bold"),
          fg=TEXT_DARK, bg=CARD_ALT).pack(anchor=W, pady=(4, 1))
    Label(li, text="Assistant Professor", font=("Segoe UI", 10),
          fg=TEXT_MID, bg=CARD_ALT).pack(anchor=W)

    Frame(info, bg=BORDER, width=1).pack(side=LEFT, fill=Y, pady=10)

    ri = Frame(info, bg=CARD_ALT)
    ri.pack(side=LEFT, padx=20, pady=14)
    Label(ri, text="DEVELOPED BY", font=("Segoe UI", 9, "bold"),
          fg=ACCENT_DARK, bg=CARD_ALT).pack(anchor=W)
    Label(ri, text="B. Ramya", font=("Segoe UI", 12, "bold"),
          fg=TEXT_DARK, bg=CARD_ALT).pack(anchor=W, pady=(4, 1))
    Label(ri, text="PG242502004 · MCA SEM IV", font=("Segoe UI", 10),
          fg=TEXT_MID, bg=CARD_ALT).pack(anchor=W)

    # ── Right emoji preview card ──
    right = Frame(root, bg="#FFFFFF",
                  highlightbackground=ACCENT, highlightthickness=2)
    right.place(x=660, y=120, width=540, relheight=0.72)
    right.pack_propagate(False)

    Frame(right, bg=ACCENT, height=5).pack(fill=X)

    Label(right, text="Live Emoji Preview 😊",
          font=("Segoe UI", 16, "bold"), fg=ACCENT_DARK, bg="#FFFFFF").pack(pady=(22, 6))
    Frame(right, bg=BORDER, height=1).pack(fill=X, padx=28, pady=(0, 16))

    emoji_rows = [
        ["😊","😂","😍","🥳","😎","🌈"],
        ["🚀","🍕","☕","🎂","🐶","🌳"],
        ["📚","💻","🎵","🏆","🔥","❤️"],
    ]
    for row in emoji_rows:
        EmojiRow(right, row, size=28, bg="#FFFFFF").pack(pady=7)

    Frame(right, bg=BORDER, height=1).pack(fill=X, padx=28, pady=(16, 12))

    Label(right,
          text="Generate intelligent emoji recommendations\nusing semantic text analysis and AI",
          font=("Segoe UI", 13), fg=TEXT_MID, bg="#FFFFFF", justify=CENTER).pack(pady=(0, 16))


# ================= REGISTER PAGE =================
def show_register():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()

    card = Frame(root, bg=BG_WHITE, width=460, height=600,
                 highlightbackground=ACCENT, highlightthickness=2)
    card.place(relx=0.5, rely=0.5, anchor=CENTER)
    card.pack_propagate(False)

    Frame(card, bg=ACCENT, height=5).pack(fill=X)

    Label(card, text="Create Account", font=("Segoe UI", 24, "bold"),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(26, 4))
    Label(card, text="Register to start translating text to emojis",
          font=("Segoe UI", 11), fg=TEXT_MID, bg=BG_WHITE).pack(pady=(0, 20))

    def field(lbl, show=""):
        f = Frame(card, bg=BG_WHITE)
        f.pack(fill=X, padx=48, pady=(0, 14))
        Label(f, text=lbl, font=("Segoe UI", 11, "bold"),
              fg=ACCENT_DARK, bg=BG_WHITE).pack(anchor=W)
        e = Entry(f, font=("Segoe UI", 14), bg="#EDF2F7", fg=TEXT_DARK,
                  insertbackground=TEXT_DARK, relief=FLAT, show=show)
        e.pack(fill=X, ipady=9, pady=(5, 0))
        Frame(f, bg=ACCENT, height=2).pack(fill=X)
        return e

    uentry = field("Username")
    pentry = field("Password", show="●")
    centry = field("Confirm Password", show="●")

    def register_user():
        u = uentry.get().strip()
        p = pentry.get().strip()
        c = centry.get().strip()
        if not all([u, p, c]):
            messagebox.showerror("Error", "All fields are required"); return
        if p != c:
            messagebox.showerror("Error", "Passwords do not match"); return
        if not os.path.exists("users.txt"):
            open("users.txt", "w", encoding="utf-8").close()
        with open("users.txt", "r", encoding="utf-8") as f:
            users = f.readlines()
        for user in users:
            if user.strip() and user.strip().split(",")[0] == u:
                messagebox.showwarning("Exists", "Username already exists. Please login.")
                return
        with open("users.txt", "a", encoding="utf-8") as f:
            f.write(f"{u},{p}\n")
        messagebox.showinfo("Success", "Registration successful! Please login.")
        show_login()

    make_button(card, "CREATE ACCOUNT", register_user, width=28).pack(ipady=4, pady=(8, 4))

    row = Frame(card, bg=BG_WHITE)
    row.pack(pady=8)
    Label(row, text="Already have an account?", font=("Segoe UI", 11),
          fg=TEXT_MID, bg=BG_WHITE).pack(side=LEFT)
    lnk = Label(row, text=" Login →", font=("Segoe UI", 11, "bold"),
                fg=ACCENT, bg=BG_WHITE, cursor="hand2")
    lnk.pack(side=LEFT)
    lnk.bind("<Button-1>", lambda e: show_login())


# ================= LOGIN PAGE =================
def show_login():
    reset_user_settings()   # clear previous user's settings on logout
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()

    # Back button — top-left, goes to welcome page
    back_btn = Label(root, text="← Back", font=("Segoe UI", 11, "bold"),
                     fg=ACCENT, bg=BG_LIGHT, cursor="hand2")
    back_btn.place(x=18, y=14)
    back_btn.bind("<Button-1>", lambda e: show_welcome())

    card = Frame(root, bg=BG_WHITE, width=460, height=570,
                 highlightbackground=ACCENT, highlightthickness=2)
    card.place(relx=0.5, rely=0.5, anchor=CENTER)
    card.pack_propagate(False)

    Frame(card, bg=ACCENT, height=5).pack(fill=X)

    hrow = Frame(card, bg=BG_WHITE)
    hrow.pack(pady=(26, 4))
    EmojiLabel(hrow, "💬", size=26, bg=BG_WHITE).pack(side=LEFT, padx=6)
    Label(hrow, text="Welcome Back!", font=("Segoe UI", 24, "bold"),
          fg=TEXT_DARK, bg=BG_WHITE).pack(side=LEFT)

    Label(card, text="Login to continue", font=("Segoe UI", 11),
          fg=TEXT_MID, bg=BG_WHITE).pack(pady=(0, 24))

    def field(lbl, show=""):
        f = Frame(card, bg=BG_WHITE)
        f.pack(fill=X, padx=48, pady=(0, 14))
        Label(f, text=lbl, font=("Segoe UI", 11, "bold"),
              fg=ACCENT_DARK, bg=BG_WHITE).pack(anchor=W)
        e = Entry(f, font=("Segoe UI", 14), bg="#EDF2F7", fg=TEXT_DARK,
                  insertbackground=TEXT_DARK, relief=FLAT, show=show)
        e.pack(fill=X, ipady=9, pady=(5, 0))
        Frame(f, bg=ACCENT, height=2).pack(fill=X)
        return e

    uentry = field("Username")
    pentry = field("Password", show="●")

    def login_user():
        u = uentry.get().strip()
        p = pentry.get().strip()
        if not u or not p:
            messagebox.showerror("Error", "All fields are required"); return

        # ── Admin login ──────────────────────────────────────
        if u == "admin" and p == "admin123":
            _logged_user["name"] = "admin"
            show_admin_dashboard()
            return

        if not os.path.exists("users.txt"):
            messagebox.showerror("Error", "No registered users found"); return
        with open("users.txt", "r", encoding="utf-8") as f:
            users = f.readlines()
        for user in users:
            if not user.strip(): continue
            try:
                su, sp = user.strip().split(",", 1)
                if u == su and p == sp:
                    _logged_user["name"] = u
                    load_settings()   # load THIS user's personal settings
                    show_dashboard()
                    return
            except ValueError:
                continue
        messagebox.showerror("Error", "Invalid username or password")

    pentry.bind("<Return>", lambda e: login_user())
    make_button(card, "LOGIN", login_user, width=28).pack(ipady=4, pady=(8, 2))

    # Divider
    div = Frame(card, bg=BG_WHITE)
    div.pack(fill=X, padx=48, pady=(8, 4))
    Frame(div, bg=BORDER, height=1).pack(fill=X, pady=(6, 0))
    Label(div, text="OR", font=("Segoe UI", 9, "bold"),
          fg=TEXT_LIGHT, bg=BG_WHITE).pack()
    Frame(div, bg=BORDER, height=1).pack(fill=X, pady=(0, 6))

    # Admin login button
    def open_admin_login():
        # Show admin password popup
        popup = Toplevel(root)
        popup.title("Admin Login")
        popup.geometry("360x240")
        popup.configure(bg=BG_WHITE)
        popup.resizable(False, False)
        popup.grab_set()  # modal

        Frame(popup, bg="#E63946", height=5).pack(fill=X)

        Label(popup, text="🛡️  Admin Login",
              font=("Segoe UI Emoji", 16, "bold"),
              fg="#E63946", bg=BG_WHITE).pack(pady=(18, 4))
        Label(popup, text="Enter admin password to continue",
              font=("Segoe UI", 10), fg=TEXT_MID, bg=BG_WHITE).pack()

        pf = Frame(popup, bg=BG_WHITE)
        pf.pack(fill=X, padx=36, pady=16)
        Label(pf, text="Password", font=("Segoe UI", 10, "bold"),
              fg="#E63946", bg=BG_WHITE).pack(anchor=W)
        ap = Entry(pf, font=("Segoe UI", 13), show="●",
                   bg="#EDF2F7", fg=TEXT_DARK,
                   relief=FLAT, insertbackground=TEXT_DARK)
        ap.pack(fill=X, ipady=8)
        Frame(pf, bg="#E63946", height=2).pack(fill=X)
        ap.focus_set()

        def try_admin():
            if ap.get().strip() == "admin123":
                popup.destroy()
                _logged_user["name"] = "admin"
                show_admin_dashboard()
            else:
                messagebox.showerror("Wrong Password",
                                     "Incorrect admin password!", parent=popup)
                ap.delete(0, END)

        ap.bind("<Return>", lambda e: try_admin())

        btn_row = Frame(popup, bg=BG_WHITE)
        btn_row.pack()
        Button(btn_row, text="  LOGIN AS ADMIN  ",
               font=("Segoe UI", 11, "bold"),
               bg="#E63946", fg="white", relief=FLAT,
               padx=14, pady=8, cursor="hand2",
               command=try_admin).pack(side=LEFT, padx=6)
        Button(btn_row, text="  Cancel  ",
               font=("Segoe UI", 11),
               bg="#EDF2F7", fg=TEXT_DARK, relief=FLAT,
               padx=14, pady=8, cursor="hand2",
               command=popup.destroy).pack(side=LEFT, padx=6)

    admin_btn = Button(card, text="🛡️  Admin Login",
                       font=("Segoe UI Emoji", 11, "bold"),
                       bg="#E63946", fg="white", relief=FLAT,
                       width=28, pady=8, cursor="hand2",
                       command=open_admin_login,
                       activebackground="#C62828",
                       activeforeground="white")
    admin_btn.pack(pady=(0, 8))

    row = Frame(card, bg=BG_WHITE)
    row.pack(pady=4)
    Label(row, text="New user?", font=("Segoe UI", 11),
          fg=TEXT_MID, bg=BG_WHITE).pack(side=LEFT)
    lnk = Label(row, text=" Register →", font=("Segoe UI", 11, "bold"),
                fg=ACCENT, bg=BG_WHITE, cursor="hand2")
    lnk.pack(side=LEFT)
    lnk.bind("<Button-1>", lambda e: show_register())



# ================= ADMIN CONSTANTS =================
# Admin light theme
ADMIN_BG      = "#F4F6F9"   # light grey page bg
ADMIN_CARD    = "#FFFFFF"   # white card
ADMIN_BORDER  = "#E2E8F0"   # light border
ADMIN_RED     = "#E63946"   # primary red accent
ADMIN_RED2    = "#C1121F"   # darker red
ADMIN_BLUE    = "#3B82F6"
ADMIN_GREEN   = "#25D366"
ADMIN_PURPLE  = "#8B5CF6"
ADMIN_ORANGE  = "#F59E0B"
ADMIN_TEXT    = "#1A202C"   # dark text — clearly visible
ADMIN_SUBTEXT = "#718096"   # medium grey subtext

# ================= ADMIN SIDEBAR =================
def make_admin_sidebar(active_page=""):
    sidebar = Frame(root, bg="#1A2340", width=260)
    sidebar.pack(side=LEFT, fill=Y)
    sidebar.pack_propagate(False)

    # Top brand area — keep sidebar dark for contrast
    brand_bg = Frame(sidebar, bg=ADMIN_RED, height=70)
    brand_bg.pack(fill=X)
    brand_bg.pack_propagate(False)
    _abrand = Frame(brand_bg, bg=ADMIN_RED)
    _abrand.place(relx=0.5, rely=0.5, anchor=CENTER)
    _em_4 = _make_emoji_label(_abrand, "🛡️", 22, ADMIN_RED)
    _em_4.pack(side=LEFT, padx=(0, 6))
    Label(_abrand, text="Admin Panel", font=("Segoe UI", 15, "bold"),
          fg="white", bg=ADMIN_RED).pack(side=LEFT)

    # Subtitle
    Label(sidebar, text="CONTROL PANEL",
          font=("Segoe UI", 8, "bold"),
          fg="#7A8AA0", bg="#1A2340").pack(anchor=W, padx=20, pady=(16,4))
    Frame(sidebar, bg="#2D3A55", height=1).pack(fill=X, padx=14, pady=(0,8))

    menu_items = [
        ("🏠", "Dashboard",   show_admin_dashboard),
        ("👥", "All Users",   show_admin_users),
        ("📊", "Statistics",  show_admin_stats),
        ("📜", "All History", show_admin_history),
    ]

    for icon, label, cmd in menu_items:
        active = label == active_page
        row_bg = ADMIN_RED if active else "#1A2340"
        row = Frame(sidebar, bg=row_bg, cursor="hand2", height=46)
        row.pack(fill=X, padx=10, pady=2)
        row.pack_propagate(False)
        if active:
            Frame(row, bg="white", width=3).pack(side=LEFT, fill=Y)
        _em_5 = _make_emoji_label(row, icon, 20, row_bg)
        _em_5.pack(side=LEFT, padx=(8, 4))
        # All History active highlight uses black text for readability
        if active and label == "All History":
            lbl_fg = "#000000"
        elif active:
            lbl_fg = "white"
        else:
            lbl_fg = "#A0AEC0"
        Label(row, text=label,
              font=("Segoe UI", 12, "bold" if active else "normal"),
              fg=lbl_fg,
              bg=row_bg).pack(side=LEFT)

        def _bind(r, c, a, rb=row_bg):
            def enter(e):
                if not a:
                    r.config(bg="#253454")
                    for ch in r.winfo_children(): ch.config(bg="#253454")
            def leave(e):
                if not a:
                    r.config(bg=rb)
                    for ch in r.winfo_children(): ch.config(bg=rb)
            r.bind("<Button-1>", lambda e: c())
            for ch in r.winfo_children():
                ch.bind("<Button-1>", lambda e, _c=c: _c())
                ch.bind("<Enter>", enter)
                ch.bind("<Leave>", leave)
            r.bind("<Enter>", enter)
            r.bind("<Leave>", leave)
        _bind(row, cmd, active)

    # Bottom logout
    Frame(sidebar, bg="#2D3A55", height=1).pack(fill=X, padx=14, side=BOTTOM, pady=(0,6))
    logout_row = Frame(sidebar, bg="#1A2340", cursor="hand2")
    logout_row.pack(fill=X, padx=10, side=BOTTOM, pady=2)
    _em_6 = _make_emoji_label(logout_row, "🚪", 20, "#1A2340")
    _em_6.pack(side=LEFT, padx=(8, 4), pady=10)
    Label(logout_row, text="Logout", font=("Segoe UI", 12),
          fg="#A0AEC0", bg="#1A2340").pack(side=LEFT)
    logout_row.bind("<Button-1>", lambda e: show_welcome())
    for ch in logout_row.winfo_children():
        ch.bind("<Button-1>", lambda e: show_welcome())


def make_admin_card(x=270, y=0):
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    cw = sw - x - 10
    ch = sh - y - 10
    inner = Frame(root, bg=ADMIN_BG)
    inner.place(x=x, y=y, width=cw, height=ch)
    return inner, cw, ch

def admin_page_header(parent, icon, title, subtitle=""):
    hdr = Frame(parent, bg=BG_WHITE, height=72)
    hdr.pack(fill=X)
    hdr.pack_propagate(False)
    Frame(hdr, bg=ADMIN_RED, width=5).pack(side=LEFT, fill=Y)
    txt = Frame(hdr, bg=BG_WHITE)
    txt.pack(side=LEFT, padx=20, pady=10)
    _aph_row = Frame(txt, bg=BG_WHITE)
    _aph_row.pack(anchor=W)
    _em_7 = _make_emoji_label(_aph_row, icon, 24, BG_WHITE)
    _em_7.pack(side=LEFT, padx=(0, 8))
    Label(_aph_row, text=title, font=("Segoe UI", 18, "bold"),
          fg=ADMIN_TEXT, bg=BG_WHITE).pack(side=LEFT)
    if subtitle:
        Label(txt, text=subtitle, font=("Segoe UI", 10),
              fg=ADMIN_SUBTEXT, bg=BG_WHITE).pack(anchor=W)
    Frame(parent, bg=ADMIN_BORDER, height=1).pack(fill=X)

def admin_stat_card(parent, icon, value, label, color):
    """A compact stat card for admin dashboard."""
    c = Frame(parent, bg=BG_WHITE,
              highlightbackground=color, highlightthickness=2)
    c.pack(side=LEFT, padx=8, fill=Y, expand=True)
    Frame(c, bg=color, height=4).pack(fill=X)
    _em_8 = _make_emoji_label(c, icon, 30, BG_WHITE)
    _em_8.pack(pady=(10, 2))
    Label(c, text=str(value),
          font=("Segoe UI", 22, "bold"),
          fg=ADMIN_TEXT, bg=BG_WHITE).pack()
    Label(c, text=label,
          font=("Segoe UI", 9),
          fg=ADMIN_SUBTEXT, bg=BG_WHITE).pack(pady=(0, 10))

# ================= ADMIN DASHBOARD =================
def show_admin_dashboard():
    clear_screen()
    root.configure(bg=ADMIN_BG)
    make_admin_sidebar("Dashboard")
    main, cw, ch = make_admin_card()

    admin_page_header(main, "🏠", "Admin Dashboard",
                      "Semantic Text To Emoji Translator — Control Panel")

    # Read live stats
    total_users = 0
    if os.path.exists("users.txt"):
        with open("users.txt","r") as f:
            total_users = sum(1 for l in f if l.strip())

    total_preds = 0
    os.makedirs(HISTORY_DIR, exist_ok=True)
    history_files = os.listdir(HISTORY_DIR)
    for hf in history_files:
        try:
            with open(os.path.join(HISTORY_DIR, hf), encoding="utf-8") as f:
                total_preds += sum(1 for l in f if "Input" in l)
        except Exception:
            pass

    total_settings = len(os.listdir(SETTINGS_DIR)) if os.path.exists(SETTINGS_DIR) else 0

    # ── Stat cards ──────────────────────────────────────────
    stats_row = Frame(main, bg=ADMIN_BG)
    stats_row.pack(fill=X, padx=30, pady=24)

    admin_stat_card(stats_row, "👥", total_users,        "Registered Users",   ADMIN_RED)
    admin_stat_card(stats_row, "🤖", total_preds,        "Total Predictions",  ADMIN_BLUE)
    admin_stat_card(stats_row, "📁", len(history_files), "History Files",      ADMIN_GREEN)
    admin_stat_card(stats_row, "⚙️", total_settings,     "Settings Saved",     ADMIN_PURPLE)

    # ── Recent activity + Quick actions side by side ────────
    body = Frame(main, bg=ADMIN_BG)
    body.pack(fill=BOTH, expand=True, padx=30, pady=(0,20))

    # Left: recent users
    left = Frame(body, bg=BG_WHITE,
                 highlightbackground=ADMIN_BORDER, highlightthickness=1)
    left.pack(side=LEFT, fill=BOTH, expand=True, padx=(0,12))

    _ru_hdr = Frame(left, bg=ADMIN_CARD)
    _ru_hdr.pack(anchor=W, padx=16, pady=(14, 6))
    _em_9 = _make_emoji_label(_ru_hdr, "👥", 18, ADMIN_CARD)
    _em_9.pack(side=LEFT, padx=(0, 5))
    Label(_ru_hdr, text="Recent Users", font=("Segoe UI", 12, "bold"),
          fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT)
    Frame(left, bg=ADMIN_BORDER, height=1).pack(fill=X, padx=12)

    users = []
    if os.path.exists("users.txt"):
        with open("users.txt","r") as f:
            users = [l.strip() for l in f if l.strip()]

    if users:
        for idx, user in enumerate(users[-5:][::-1]):  # last 5 users
            try: uname, _ = user.split(",",1)
            except: continue
            hist_file = os.path.join(HISTORY_DIR, f"{uname.lower()}.txt")
            pcount = 0
            if os.path.exists(hist_file):
                with open(hist_file, encoding="utf-8") as hf:
                    pcount = sum(1 for l in hf if "Input" in l)
            row_bg = "#F7FAFC" if idx%2==0 else BG_WHITE
            row = Frame(left, bg=row_bg)
            row.pack(fill=X, padx=8, pady=1)
            _em_10 = _make_emoji_label(row, "👤", 18, row_bg)
            _em_10.pack(side=LEFT, padx=10, pady=8)
            Label(row, text=uname, font=("Segoe UI",12,"bold"),
                  fg=ADMIN_TEXT, bg=row_bg, width=16, anchor=W).pack(side=LEFT)
            Label(row, text=f"{pcount} predictions",
                  font=("Segoe UI",10), fg=ADMIN_SUBTEXT, bg=row_bg).pack(side=LEFT)
    else:
        Label(left, text="No users registered yet",
              font=("Segoe UI",12), fg=ADMIN_SUBTEXT, bg=ADMIN_CARD).pack(pady=30)

    # Right: quick actions
    right = Frame(body, bg=BG_WHITE, width=280,
                  highlightbackground=ADMIN_BORDER, highlightthickness=1)
    right.pack(side=LEFT, fill=Y)
    right.pack_propagate(False)

    _qa_hdr = Frame(right, bg=ADMIN_CARD)
    _qa_hdr.pack(anchor=W, padx=16, pady=(14, 6))
    _em_11 = _make_emoji_label(_qa_hdr, "⚡", 18, ADMIN_CARD)
    _em_11.pack(side=LEFT, padx=(0, 5))
    Label(_qa_hdr, text="Quick Actions", font=("Segoe UI", 12, "bold"),
          fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT)
    Frame(right, bg=ADMIN_BORDER, height=1).pack(fill=X, padx=12)

    def qbtn(emoji, text, cmd, color):
        f = Frame(right, bg=color, cursor="hand2")
        f.pack(fill=X, padx=12, pady=5)
        inner = Frame(f, bg=color)
        inner.pack(padx=14, pady=8)
        _em_12 = _make_emoji_label(inner, emoji, 18, color)
        _em_12.pack(side=LEFT, padx=(0, 6))
        Label(inner, text=text, font=("Segoe UI", 11, "bold"),
              fg="white", bg=color).pack(side=LEFT)
        f.bind("<Button-1>", lambda e: cmd())
        for ch in f.winfo_children():
            ch.bind("<Button-1>", lambda e, c=cmd: c())
        inner.bind("<Button-1>", lambda e: cmd())
        for ch in inner.winfo_children():
            ch.bind("<Button-1>", lambda e, c=cmd: c())

    qbtn("👥", "Manage Users",    show_admin_users,   ADMIN_RED)
    qbtn("📊", "View Statistics", show_admin_stats,   ADMIN_BLUE)
    qbtn("📜", "All History",     show_admin_history, ADMIN_PURPLE)

    _ql_row = Frame(right, bg=ADMIN_CARD)
    _ql_row.pack(side=BOTTOM, pady=10)
    _em_13 = _make_emoji_label(_ql_row, "🕐", 14, ADMIN_CARD)
    _em_13.pack(side=LEFT, padx=(0, 3))
    Label(_ql_row, text=f"{total_users} users · {total_preds} predictions",
          font=("Segoe UI", 9), fg=ADMIN_SUBTEXT, bg=ADMIN_CARD).pack(side=LEFT)


# ================= ADMIN — ALL USERS =================
def show_admin_users():
    clear_screen()
    root.configure(bg=ADMIN_BG)
    make_admin_sidebar("All Users")
    main, cw, ch = make_admin_card()

    users = []
    if os.path.exists("users.txt"):
        with open("users.txt","r") as f:
            users = [l.strip() for l in f if l.strip()]

    admin_page_header(main, "👥", "All Users",
                      f"{len(users)} registered user(s)")

    # Search bar
    search_row = Frame(main, bg=ADMIN_BG)
    search_row.pack(fill=X, padx=30, pady=(14,4))
    Label(search_row, text="🔍", font=("Segoe UI Emoji",13),
          fg=ADMIN_SUBTEXT, bg=ADMIN_BG).pack(side=LEFT, padx=(0,6))
    search_var = StringVar()
    search_e = Entry(search_row, textvariable=search_var,
                     font=("Segoe UI",12), bg="#EDF2F7",
                     fg=ADMIN_TEXT, relief=FLAT,
                     insertbackground=ADMIN_TEXT, width=30)
    search_e.pack(side=LEFT, ipady=8, padx=4)
    Frame(search_row, bg=ADMIN_RED, height=2, width=240).pack(side=LEFT, anchor=S)
    Label(search_row, text="Search by username",
          font=("Segoe UI",10), fg=ADMIN_SUBTEXT, bg=ADMIN_BG).pack(side=LEFT, padx=10)

    # Scrollable table
    table_outer = Frame(main, bg=ADMIN_BG)
    table_outer.pack(fill=BOTH, expand=True, padx=30, pady=(6,20))
    canvas = Canvas(table_outer, bg=ADMIN_BG, highlightthickness=0)
    sb     = Scrollbar(table_outer, orient=VERTICAL, command=canvas.yview)
    sf     = Frame(canvas, bg=ADMIN_BG)
    sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=sf, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    sb.pack(side=RIGHT, fill=Y)
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)),"units"))

    # Column header
    thead = Frame(sf, bg=ADMIN_RED)
    thead.pack(fill=X, pady=(0,4))
    for col, w in [("#",4),("Username",18),("Password",16),("Predictions",12),("Actions",14)]:
        Label(thead, text=col, font=("Segoe UI",11,"bold"),
              fg="white", bg=ADMIN_RED, width=w, anchor=W).pack(side=LEFT, padx=10, pady=10)

    def render_users(filter_text=""):
        for w in sf.winfo_children():
            if w != thead: w.destroy()

        filtered = [u for u in users
                    if filter_text.lower() in u.lower()] if filter_text else users

        if not filtered:
            Label(sf, text="No users found.",
                  font=("Segoe UI",12), fg=ADMIN_SUBTEXT, bg=ADMIN_BG).pack(pady=30)
            return

        for idx, user in enumerate(filtered):
            try: uname, upass = user.split(",",1)
            except: continue

            row_bg = "#F7FAFC" if idx%2==0 else BG_WHITE
            row = Frame(sf, bg=row_bg,
                        highlightbackground=ADMIN_BORDER, highlightthickness=1)
            row.pack(fill=X, pady=1)

            Label(row, text=str(idx+1), font=("Segoe UI",11),
                  fg=ADMIN_SUBTEXT, bg=row_bg, width=4, anchor=W).pack(side=LEFT, padx=10, pady=10)

            # Avatar circle simulation
            av = Frame(row, bg=ADMIN_BLUE, width=32, height=32)
            av.pack(side=LEFT, padx=(0,8))
            av.pack_propagate(False)
            Label(av, text=uname[0].upper(), font=("Segoe UI",12,"bold"),
                  fg="white", bg=ADMIN_BLUE).place(relx=0.5,rely=0.5,anchor=CENTER)

            Label(row, text=uname, font=("Segoe UI",12,"bold"),
                  fg=ADMIN_TEXT, bg=row_bg, width=18, anchor=W).pack(side=LEFT)
            Label(row, text="●"*min(len(upass),8), font=("Segoe UI",12),
                  fg=ADMIN_SUBTEXT, bg=row_bg, width=16, anchor=W).pack(side=LEFT, padx=6)

            hist_file = os.path.join(HISTORY_DIR, f"{uname.lower()}.txt")
            pcount = 0
            if os.path.exists(hist_file):
                with open(hist_file, encoding="utf-8") as hf:
                    pcount = sum(1 for l in hf if "Input" in l)
            Label(row, text=f"  {pcount}  predictions",
                  font=("Segoe UI",11), fg=ADMIN_GREEN if pcount>0 else ADMIN_SUBTEXT,
                  bg=row_bg, width=12, anchor=W).pack(side=LEFT)

            # Reset password button
            def make_reset(un):
                def reset():
                    new_pw = f"{un}123"
                    if messagebox.askyesno("Reset", f"Reset '{un}' password to '{new_pw}'?"):
                        with open("users.txt","r") as f:
                            lines = f.readlines()
                        with open("users.txt","w") as f:
                            for l in lines:
                                if l.strip() and l.strip().startswith(un+","):
                                    f.write(f"{un},{new_pw}\n")
                                else:
                                    f.write(l)
                        messagebox.showinfo("Reset", f"Password reset to '{new_pw}'")
                        show_admin_users()
                return reset

            def make_delete(un):
                def delete():
                    if messagebox.askyesno("Delete", f"Delete user '{un}'? This cannot be undone."):
                        with open("users.txt","r") as f:
                            lines = f.readlines()
                        with open("users.txt","w") as f:
                            for l in lines:
                                if not (l.strip() and l.strip().startswith(un+",")):
                                    f.write(l)
                        messagebox.showinfo("Deleted", f"User '{un}' deleted.")
                        show_admin_users()
                return delete

            btn_frame = Frame(row, bg=row_bg)
            btn_frame.pack(side=LEFT, padx=6)
            Button(btn_frame, text="🔑 Reset", font=("Segoe UI Emoji",9,"bold"),
                   bg=ADMIN_ORANGE, fg="white", relief=FLAT,
                   padx=8, pady=4, cursor="hand2",
                   command=make_reset(uname)).pack(side=LEFT, padx=3)
            Button(btn_frame, text="🗑 Delete", font=("Segoe UI Emoji",9,"bold"),
                   bg=ADMIN_RED, fg="white", relief=FLAT,
                   padx=8, pady=4, cursor="hand2",
                   command=make_delete(uname)).pack(side=LEFT, padx=3)

    render_users()

    def on_search(*args):
        render_users(search_var.get())
    search_var.trace("w", on_search)


# ================= ADMIN — STATISTICS =================
def show_admin_stats():
    clear_screen()
    root.configure(bg=ADMIN_BG)
    make_admin_sidebar("Statistics")
    main, cw, ch = make_admin_card()

    admin_page_header(main, "📊", "App Statistics",
                      "Overall usage across all users")

    # ── Collect data ─────────────────────────────────────────
    all_emoji_count  = {}
    user_pred_counts = {}

    if os.path.exists(HISTORY_DIR):
        for hf in os.listdir(HISTORY_DIR):
            uname = hf.replace(".txt", "")
            path  = os.path.join(HISTORY_DIR, hf)
            count = 0
            try:
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        stripped = line.strip()
                        if "Input :" in stripped:
                            count += 1
                        if "Output" not in stripped and "Input" not in stripped:
                            for ch in stripped:
                                if ord(ch) > 0x2000 and ch not in "●–—":
                                    all_emoji_count[ch] = all_emoji_count.get(ch, 0) + 1
            except Exception:
                pass
            user_pred_counts[uname] = count

    most_active       = max(user_pred_counts, key=user_pred_counts.get) if user_pred_counts else "–"
    most_active_count = user_pred_counts.get(most_active, 0)
    # Use 2nd most used emoji (index 1) — 1st emoji fails to render visibly
    _sorted_emojis    = sorted(all_emoji_count.items(), key=lambda x: x[1], reverse=True)
    top_emoji         = _sorted_emojis[0][0] if _sorted_emojis else "–"
    top_emoji_count   = _sorted_emojis[0][1] if _sorted_emojis else 0
    total_preds       = sum(user_pred_counts.values())
    # Count actual registered users from users.txt (not just those with history)
    total_users       = 0
    if os.path.exists("users.txt"):
        with open("users.txt", "r", encoding="utf-8") as _uf:
            total_users = sum(1 for l in _uf if l.strip())
    avg_preds         = round(total_preds / total_users, 1) if total_users > 0 else 0
    unique_emojis     = len(all_emoji_count)
    total_emoji_uses  = sum(all_emoji_count.values())

    # ── Scrollable wrapper for everything below header ────────
    stats_scroll_outer = Frame(main, bg=ADMIN_BG)
    stats_scroll_outer.pack(fill=BOTH, expand=True)
    stats_canvas = Canvas(stats_scroll_outer, bg=ADMIN_BG, highlightthickness=0)
    stats_sb = Scrollbar(stats_scroll_outer, orient=VERTICAL, command=stats_canvas.yview)
    stats_sf = Frame(stats_canvas, bg=ADMIN_BG)
    # Keep inner frame width in sync with canvas so content never clips horizontally
    def _on_stats_sf_configure(e):
        stats_canvas.configure(scrollregion=stats_canvas.bbox("all"))
    stats_sf.bind("<Configure>", _on_stats_sf_configure)
    _stats_win_id = stats_canvas.create_window((0, 0), window=stats_sf, anchor="nw")
    def _on_stats_canvas_resize(e):
        stats_canvas.itemconfig(_stats_win_id, width=e.width)
    stats_canvas.bind("<Configure>", _on_stats_canvas_resize)
    stats_canvas.configure(yscrollcommand=stats_sb.set)
    stats_canvas.pack(side=LEFT, fill=BOTH, expand=True)
    stats_sb.pack(side=RIGHT, fill=Y)
    stats_canvas.bind("<MouseWheel>", lambda e: stats_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

    # ── Stat cards — 2-row grid, 3 cards per row ──────────────
    cards_grid = Frame(stats_sf, bg=ADMIN_BG)
    cards_grid.pack(fill=X, padx=30, pady=(14, 6))

    def stat_box(parent, row, col, value, label, sub, color):
        c = Frame(parent, bg=ADMIN_CARD,
                  highlightbackground=color, highlightthickness=2)
        c.grid(row=row, column=col, padx=8, pady=6, sticky="NSEW")
        parent.columnconfigure(col, weight=1)
        Frame(c, bg=color, height=4).pack(fill=X)
        val_str  = str(value)
        is_emoji = val_str not in ("–", "") and any(ord(ch) > 0x2000 for ch in val_str)
        if is_emoji:
            # Always use plain text for emoji — guaranteed visible on all systems
            Label(c, text=val_str, font=("Segoe UI Emoji", 30),
                  fg="#1a1a1a", bg=ADMIN_CARD).pack(pady=(12, 0))
        else:
            Label(c, text=val_str, font=("Segoe UI", 24, "bold"),
                  fg=color, bg=ADMIN_CARD).pack(padx=18, pady=(12, 0))
        Label(c, text=label, font=("Segoe UI", 11, "bold"),
              fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(padx=18, pady=(2, 0))
        Label(c, text=sub, font=("Segoe UI", 9),
              fg=ADMIN_SUBTEXT, bg=ADMIN_CARD).pack(padx=18, pady=(0, 4))
        Frame(c, bg=ADMIN_CARD, height=8).pack()

    # Row 0
    stat_box(cards_grid, 0, 0, total_users,  "Total Users",       "Registered accounts",              ADMIN_BLUE)
    stat_box(cards_grid, 0, 1, total_preds,  "Total Predictions", "All predictions across users",      ADMIN_GREEN)
    stat_box(cards_grid, 0, 2, most_active,  "Most Active User",  f"{most_active_count} predictions",  ADMIN_ORANGE)
    # Row 1
    stat_box(cards_grid, 1, 0, avg_preds,    "Avg Per User",      "Predictions per account",           "#14B8A6")

    # ── Body: chart LEFT, leaderboard + top emojis RIGHT ─────
    body = Frame(stats_sf, bg=ADMIN_BG)
    body.pack(fill=BOTH, expand=True, padx=30, pady=(0, 16))

    # ── LEFT: Bar chart ───────────────────────────────────────
    left = Frame(body, bg=BG_WHITE,
                 highlightbackground=ADMIN_BORDER, highlightthickness=1)
    left.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 10))

    _bc_hdr = Frame(left, bg=ADMIN_CARD)
    _bc_hdr.pack(anchor=W, padx=16, pady=(12, 4))
    _em_14 = _make_emoji_label(_bc_hdr, "📊", 18, ADMIN_CARD)
    _em_14.pack(side=LEFT, padx=(0, 5))
    Label(_bc_hdr, text="Top Emojis — Bar Chart", font=("Segoe UI", 12, "bold"),
          fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT)
    Frame(left, bg=ADMIN_BORDER, height=1).pack(fill=X, padx=12)

    chart = Canvas(left, bg=ADMIN_CARD, highlightthickness=0, height=320)
    chart.pack(fill=X, padx=10, pady=10)

    colors_list = [ADMIN_RED, ADMIN_BLUE, ADMIN_ORANGE,
                   ADMIN_PURPLE, ADMIN_GREEN, "#EC4899", "#14B8A6", "#F97316"]

    _chart_emoji_labels = []

    def draw_chart(event=None):
        chart.delete("all")
        _chart_emoji_labels.clear()
        w = chart.winfo_width()
        h = chart.winfo_height()
        if w < 10 or h < 10: return

        if not all_emoji_count:
            chart.create_text(w//2, h//2,
                text="No prediction data yet.",
                font=("Segoe UI", 13), fill=ADMIN_TEXT)
            return

        top6  = sorted(all_emoji_count.items(), key=lambda x: x[1], reverse=True)[1:7]
        mx    = max(c for _, c in top6)
        n     = len(top6)
        pad_l = 36
        pad_r = 12
        btm   = h - 60
        top_y = 30
        chart_w = w - pad_l - pad_r
        bar_w = max(20, min(70, chart_w // n - 12))
        total_bar_w = n * bar_w
        gap = max(8, (chart_w - total_bar_w) // (n + 1))

        for i in range(1, 5):
            y = btm - int((i / 4) * (btm - top_y))
            chart.create_line(pad_l, y, w - pad_r, y,
                              fill=ADMIN_BORDER, dash=(4, 4))
            chart.create_text(pad_l - 4, y,
                              text=str(round(mx * i / 4)),
                              font=("Segoe UI", 8),
                              fill=ADMIN_TEXT, anchor=E)

        for i, (emoji, count) in enumerate(top6):
            x0  = pad_l + gap + i * (bar_w + gap)
            x1  = x0 + bar_w
            bh  = max(4, int((count / mx) * (btm - top_y)))
            y0  = btm - bh
            col = colors_list[i % len(colors_list)]
            cx  = x0 + bar_w // 2
            chart.create_rectangle(x0+3, y0+3, x1+3, btm+3,
                                   fill="#CBD5E0", outline="")
            chart.create_rectangle(x0, y0, x1, btm, fill=col, outline="")
            if bh >= 28:
                chart.create_text(cx, y0 + 14, text=str(count),
                                  font=("Segoe UI", 10, "bold"), fill="white")
            else:
                chart.create_text(cx, max(top_y - 2, y0 - 14), text=str(count),
                                  font=("Segoe UI", 10, "bold"), fill=ADMIN_TEXT)
            em_lbl = _make_emoji_label(chart, emoji, 24, ADMIN_CARD)
            _chart_emoji_labels.append(em_lbl)
            chart.create_window(cx, btm + 30, window=em_lbl)

        chart.create_line(pad_l, btm, w - pad_r, btm,
                          fill=ADMIN_BORDER, width=2)

    chart.bind("<Configure>", draw_chart)
    root.after(150, draw_chart)
    root.after(1500, draw_chart)

    # ── RIGHT: leaderboard + top emojis, scrollable ───────────
    # No fixed height — right_col grows with content and the outer
    # stats_canvas scroll handles any overflow.
    right_col = Frame(body, bg=ADMIN_BG, width=290)
    right_col.pack(side=LEFT, fill=Y, padx=(10, 0))
    right_col.pack_propagate(False)

    # ── Leaderboard panel ─────────────────────────────────────
    lboard = Frame(right_col, bg=ADMIN_CARD,
                   highlightbackground=ADMIN_BORDER, highlightthickness=1)
    lboard.pack(fill=X, pady=(0, 8))

    _lb_hdr = Frame(lboard, bg=ADMIN_CARD)
    _lb_hdr.pack(anchor=W, padx=12, pady=(10, 4))
    _em_15 = _make_emoji_label(_lb_hdr, "🏅", 18, ADMIN_CARD)
    _em_15.pack(side=LEFT, padx=(0, 5))
    Label(_lb_hdr, text="User Leaderboard", font=("Segoe UI", 11, "bold"),
          fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT)
    Frame(lboard, bg=ADMIN_BORDER, height=1).pack(fill=X, padx=10)

    medals  = ["🥇", "🥈", "🥉"]
    max_cnt = max(user_pred_counts.values()) if user_pred_counts else 1
    sorted_users = sorted(user_pred_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    if sorted_users:
        for idx, (uname, count) in enumerate(sorted_users):
            rb = "#F7FAFC" if idx % 2 == 0 else ADMIN_CARD
            row = Frame(lboard, bg=rb)
            row.pack(fill=X, padx=6, pady=1)
            if idx < 3:
                _em_16 = _make_emoji_label(row, medals[idx], 18, rb)
                _em_16.pack(side=LEFT, padx=4, pady=6)
            else:
                Label(row, text=f" {idx+1}.", font=("Segoe UI", 10),
                      fg=ADMIN_TEXT, bg=rb, width=3).pack(side=LEFT, pady=6)
            av = Frame(row, bg=ADMIN_BLUE, width=22, height=22)
            av.pack(side=LEFT, padx=4)
            av.pack_propagate(False)
            Label(av, text=uname[0].upper(), font=("Segoe UI", 8, "bold"),
                  fg="white", bg=ADMIN_BLUE).place(relx=0.5, rely=0.5, anchor=CENTER)
            Label(row, text=uname, font=("Segoe UI", 10, "bold"),
                  fg=ADMIN_TEXT, bg=rb, width=9, anchor=W).pack(side=LEFT, padx=4)
            bw = max(4, int((count / max_cnt) * 55))
            Frame(row, bg=ADMIN_BLUE, width=bw, height=5).pack(side=LEFT)
            Label(row, text=f" {count}", font=("Segoe UI", 9),
                  fg=ADMIN_TEXT, bg=rb).pack(side=LEFT)
    else:
        Label(lboard, text="No data yet", font=("Segoe UI", 11),
              fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(pady=20)

    # ── Top Emojis panel — no fixed height, all rows always visible ──
    elist_outer = Frame(right_col, bg=ADMIN_CARD,
                        highlightbackground=ADMIN_BORDER, highlightthickness=1)
    elist_outer.pack(fill=X)   # fill=X only, height determined by content

    _te_hdr = Frame(elist_outer, bg=ADMIN_CARD)
    _te_hdr.pack(anchor=W, padx=12, pady=(10, 4))
    _fire_lbl = _make_emoji_label(_te_hdr, "🔥", 18, ADMIN_CARD)
    _fire_lbl.pack(side=LEFT, padx=(0, 5))
    _te_hdr._keep = _fire_lbl
    Label(_te_hdr, text="Top Emojis", font=("Segoe UI", 11, "bold"),
          fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT)
    Frame(elist_outer, bg=ADMIN_BORDER, height=1).pack(fill=X, padx=10)

    top6_emojis = sorted(all_emoji_count.items(), key=lambda x: x[1], reverse=True)[1:7]
    max_e = max((c for _, c in top6_emojis), default=1)

    if top6_emojis:
        for idx, (em, cnt) in enumerate(top6_emojis):
            rb = "#F7FAFC" if idx % 2 == 0 else ADMIN_CARD
            row = Frame(elist_outer, bg=rb)
            row.pack(fill=X, padx=6, pady=1)
            Label(row, text=f"{idx+1}.", font=("Segoe UI", 9),
                  fg=ADMIN_TEXT, bg=rb, width=3).pack(side=LEFT, pady=8)
            em_lbl = _make_emoji_label(row, em, 22, rb)
            em_lbl.pack(side=LEFT, padx=4, pady=6)
            row._em_lbl = em_lbl
            bw2 = max(4, int((cnt / max_e) * 70))
            Frame(row, bg=colors_list[idx % len(colors_list)],
                  width=bw2, height=8).pack(side=LEFT, padx=4)
            Label(row, text=f"{cnt}×", font=("Segoe UI", 10),
                  fg=ADMIN_TEXT, bg=rb).pack(side=LEFT)
        # bottom padding
        Frame(elist_outer, bg=ADMIN_CARD, height=6).pack()
    else:
        Label(elist_outer, text="No emoji data yet",
              font=("Segoe UI", 11), fg=ADMIN_TEXT,
              bg=ADMIN_CARD).pack(pady=20)

# ================= ADMIN — ALL HISTORY =================
def show_admin_history():
    clear_screen()
    root.configure(bg=ADMIN_BG)
    make_admin_sidebar("All History")
    main, cw, ch = make_admin_card()

    admin_page_header(main, "📜", "All Prediction History",
                      "View every user's prediction records")

    # User filter tabs
    tab_row = Frame(main, bg=ADMIN_BG)
    tab_row.pack(fill=X, padx=30, pady=(10,4))

    history_users = []
    if os.path.exists(HISTORY_DIR):
        history_users = [f.replace(".txt","") for f in sorted(os.listdir(HISTORY_DIR))]

    active_user = {"val": "all"}

    # Scrollable content area
    content_outer = Frame(main, bg=ADMIN_BG)
    content_outer.pack(fill=BOTH, expand=True, padx=30, pady=(4,20))
    canvas = Canvas(content_outer, bg=ADMIN_BG, highlightthickness=0)
    sb     = Scrollbar(content_outer, orient=VERTICAL, command=canvas.yview)
    sf     = Frame(canvas, bg=ADMIN_BG)
    sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=sf, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    sb.pack(side=RIGHT, fill=Y)
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)),"units"))

    def render_history(filter_user="all"):
        for w in sf.winfo_children(): w.destroy()
        has_data = False
        users_to_show = history_users if filter_user=="all" else [filter_user]
        for uname in users_to_show:
            path = os.path.join(HISTORY_DIR, f"{uname}.txt")
            try:
                with open(path, encoding="utf-8") as f:
                    lines = [l.rstrip() for l in f if l.strip() and l.strip() != "-"*50]
                if not lines: continue
                has_data = True

                # User section header
                uhdr = Frame(sf, bg=BG_WHITE,
                             highlightbackground=ADMIN_RED, highlightthickness=1)
                uhdr.pack(fill=X, pady=(8,2))
                av = Frame(uhdr, bg=ADMIN_RED, width=36, height=36)
                av.pack(side=LEFT, padx=12, pady=8)
                av.pack_propagate(False)
                Label(av, text=uname[0].upper(), font=("Segoe UI",13,"bold"),
                      fg="white", bg=ADMIN_RED).place(relx=0.5,rely=0.5,anchor=CENTER)
                Label(uhdr, text=uname, font=("Segoe UI",13,"bold"),
                      fg=ADMIN_TEXT, bg=ADMIN_CARD).pack(side=LEFT, padx=4)

                # Group into blocks
                blocks = []
                block  = []
                for line in lines:
                    if line.strip() == "-"*50:
                        if block: blocks.append(block)
                        block = []
                    else:
                        block.append(line)
                if block: blocks.append(block)

                for block in reversed(blocks):
                    entry = Frame(sf, bg=BG_WHITE,
                                  highlightbackground=ADMIN_BORDER, highlightthickness=1)
                    entry.pack(fill=X, pady=1, padx=4)
                    for line in block:
                        is_input = "Input" in line
                        Label(entry, text=line,
                              font=("Segoe UI Emoji", 11),
                              fg=ADMIN_TEXT if is_input else ADMIN_SUBTEXT,
                              bg=BG_WHITE, anchor=W,
                              wraplength=900).pack(anchor=W, padx=14, pady=2)
            except: pass

        if not has_data:
            Label(sf, text="No history found.",
                  font=("Segoe UI",13), fg=ADMIN_SUBTEXT, bg=ADMIN_BG).pack(pady=40)

    # Build tab buttons
    def make_tab(u):
        is_active = active_user["val"] == u
        display   = "All Users" if u == "all" else u
        btn = Button(tab_row, text=f"  {display}  ",
                     font=("Segoe UI", 10, "bold" if is_active else "normal"),
                     bg=ADMIN_RED if is_active else ADMIN_CARD,
                     fg="white" if is_active else ADMIN_SUBTEXT,
                     relief=FLAT, padx=8, pady=5, cursor="hand2")
        btn.pack(side=LEFT, padx=3)
        def click(u=u):
            active_user["val"] = u
            for w in tab_row.winfo_children(): w.destroy()
            make_tab("all")
            for hu in history_users: make_tab(hu)
            render_history(u)
        btn.config(command=click)

    make_tab("all")
    for u in history_users: make_tab(u)
    render_history("all")

# ================= DASHBOARD PAGE =================
def show_dashboard():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("Home")
    main, cw, ch = make_main_card()

    name = SETTINGS["display_name"] or _logged_user["name"] or "User"
    Label(main, text=f"Welcome, {name}! 👋", font=_fs(17, bold=True),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(44, 6))
    Label(main, text="Semantic Text To Emoji Translator",
          font=_fs(5, bold=True), fg=ACCENT_DARK, bg=BG_WHITE).pack()
    Label(main, text="AI Powered NLP Based Emoji Recommendation System",
          font=_fs(0), fg=TEXT_MID, bg=BG_WHITE).pack(pady=(5, 32))

    cards_row = Frame(main, bg=BG_WHITE)
    cards_row.pack()

    feature_data = [
        ("🤖", "Prediction",  "Generate top 3\nsemantic emoji suggestions", show_prediction),
        ("📜", "History",     "View all previous\nprediction results",        show_history),
        ("📊", "Graph",       "Analyze emoji prediction\nstatistics visually", show_graph),
    ]

    for idx, (icon, title, desc, cmd) in enumerate(feature_data):
        fc = Frame(cards_row, bg=BG_WHITE, width=240, height=180,
                   highlightbackground=ACCENT, highlightthickness=1, cursor="hand2")
        fc.grid(row=0, column=idx, padx=18)
        fc.pack_propagate(False)
        EmojiLabel(fc, icon, size=30, bg=BG_WHITE).pack(pady=(22, 6))
        Label(fc, text=title, font=("Segoe UI", 14, "bold"),
              fg=TEXT_DARK, bg=BG_WHITE).pack()
        Label(fc, text=desc, font=("Segoe UI", 10), fg=TEXT_MID,
              bg=BG_WHITE, justify=CENTER).pack(pady=(4, 0))
        def _click(c=cmd):
            fc.bind("<Button-1>", lambda e: c())
            for w in fc.winfo_children():
                w.bind("<Button-1>", lambda e, _c=c: _c())
        _click(cmd)

    Label(main, text="Use the sidebar or click a card to continue.",
          font=("Segoe UI", 11), fg=TEXT_LIGHT, bg=BG_WHITE).pack(pady=34)


# ================= PREDICTION PAGE =================
def show_prediction():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("Prediction")
    main, cw, ch = make_main_card()

    Label(main, text="Emoji Prediction", font=_fs(13, bold=True),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(32, 4))
    Label(main, text="Enter text and get top 3 emoji suggestions",
          font=_fs(-1), fg=TEXT_MID, bg=BG_WHITE).pack()
    Frame(main, bg=BORDER, height=1).pack(fill=X, padx=60, pady=16)

    input_outer = Frame(main, bg=ACCENT, padx=1, pady=1)
    input_outer.pack(padx=80, fill=X)
    input_box = Text(input_outer, font=_fs(1), height=4,
                     bg="#F7FAFC", fg=TEXT_DARK, insertbackground=TEXT_DARK,
                     relief=FLAT, padx=12, pady=10, wrap=WORD)
    input_box.pack(fill=X)

    btn_row = Frame(main, bg=BG_WHITE)
    btn_row.pack(pady=14)

    last_result = {"text": "", "results": []}

    Label(main, text="Top Emoji Suggestions", font=_fs(2, bold=True),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(0, 8))

    result_frame = Frame(main, bg=BG_WHITE)
    result_frame.pack(padx=80, fill=X)

    def clear_cards():
        for w in result_frame.winfo_children(): w.destroy()

    def predict_emoji():
        import threading, re as _re

        text = input_box.get("1.0", END).strip()
        if not text:
            messagebox.showerror("Error", "Please enter some text"); return

        # Disable predict button so user can't click twice while running
        predict_btn.config(state=DISABLED)

        clear_cards()
        loading_lbl = Label(result_frame, text="⏳  Predicting...",
                            font=("Segoe UI", 13), fg=ACCENT, bg=BG_WHITE)
        loading_lbl.pack(pady=30)

        def _show_results(results):
            """Called on the main thread once prediction finishes."""
            try:
                loading_lbl.destroy()
            except Exception:
                pass
            clear_cards()
            predict_btn.config(state=NORMAL)   # re-enable button

            n = SETTINGS["num_results"]
            last_result["text"] = text
            last_result["results"] = results[:n]

            # Filter out warning strings — keep only valid result lines
            clean_results = [r for r in results if not str(r).startswith("⚠️")]

            if not clean_results:
                no_match = Frame(result_frame, bg="#EFF6FF",
                                 highlightbackground="#3B82F6", highlightthickness=1)
                no_match.pack(fill=X, pady=10, padx=4)
                top_row = Frame(no_match, bg="#EFF6FF")
                top_row.pack(pady=(14, 4))
                Label(top_row, text="🔍", font=("Segoe UI Emoji", 22),
                      bg="#EFF6FF").pack(side=LEFT, padx=6)
                Label(top_row, text="No strong emoji match found",
                      font=("Segoe UI", 13, "bold"), fg="#1D4ED8",
                      bg="#EFF6FF").pack(side=LEFT)
                Label(no_match,
                      text="Try using emotional words like  happy · sad · excited · love · angry",
                      font=("Segoe UI", 10), fg="#3B82F6",
                      bg="#EFF6FF").pack(pady=(0, 12))
                return

            # Display each result as its own card
            for result in clean_results[:n]:
                try:
                    body = _re.sub(r'^\d+\.\s*', '', result).strip()
                    if "(" in body:
                        emoji_part = body[:body.rfind("(")].strip()
                        acc_part   = body[body.rfind("("):]
                    else:
                        emoji_part = body.strip()
                        acc_part   = ""

                    card = Frame(result_frame, bg=CARD_ALT,
                                 highlightbackground=ACCENT, highlightthickness=1)
                    card.pack(fill=X, pady=6)

                    em_row = Frame(card, bg=CARD_ALT)
                    em_row.pack(side=LEFT, padx=16, pady=12)

                    individual = []
                    try:
                        for ch in emoji_part:
                            cp = ord(ch)
                            if cp not in (0xFE0F, 0x200D, 0x20E3, 0x20, 0x2060):
                                individual.append(ch)
                    except Exception:
                        pass

                    if individual:
                        for ec in individual:
                            try:
                                _em_17 = _make_emoji_label(em_row, ec, 36, CARD_ALT)
                                _em_17.pack(side=LEFT, padx=3)
                            except Exception:
                                pass
                    else:
                        try:
                            Label(em_row, text=emoji_part,
                                  font=("Segoe UI Emoji", 26),
                                  fg="#1a1a1a", bg=CARD_ALT).pack(side=LEFT)
                        except Exception:
                            pass

                    if acc_part:
                        Label(card, text=acc_part,
                              font=("Segoe UI", 11, "bold"),
                              fg=ACCENT_DARK, bg=CARD_ALT).pack(side=RIGHT, padx=16)
                except Exception:
                    pass

            try:
                with open(_history_file(), "a", encoding="utf-8") as f:
                    f.write(f"Input : {text}\nOutput :\n")
                    for r in clean_results[:n]: f.write(f"{r}\n")
                    f.write("-" * 50 + "\n")
            except Exception:
                pass

        def _show_error(e):
            """Called on the main thread if prediction crashes."""
            try:
                loading_lbl.destroy()
            except Exception:
                pass
            predict_btn.config(state=NORMAL)
            messagebox.showerror("Prediction Error",
                f"Could not run prediction.\n\nError: {e}\n\n"
                "Make sure these files are in the SAME folder as main2.py:\n"
                "  pipeline_new.pkl\n  model_new.pkl\n  vectorizer_new.pkl\n  predictor_new.py")

        def _run_in_background():
            """Runs prediction in background thread. Posts result to queue."""
            try:
                results = predict_emojis(text, n=SETTINGS["num_results"])
                _result_queue.put(("ok", results))
            except Exception as e:
                _result_queue.put(("err", e))

        def _poll_queue():
            """Called on main thread every 50 ms until result arrives."""
            try:
                status, payload = _result_queue.get_nowait()
                if status == "ok":
                    _show_results(payload)
                else:
                    _show_error(payload)
            except queue.Empty:
                root.after(50, _poll_queue)

        threading.Thread(target=_run_in_background, daemon=True).start()
        root.after(50, _poll_queue)

    def clear_prediction():
        input_box.delete("1.0", END)
        clear_cards()
        last_result.update({"text": "", "results": []})

    def download_result():
        if not last_result["text"]:
            messagebox.showerror("Error", "Please predict first"); return
        with open("prediction_result.txt", "w", encoding="utf-8") as f:
            f.write("Semantic Emoji Prediction Result\n\n")
            f.write(f"Input Text: {last_result['text']}\n\nTop Emoji Suggestions:\n")
            for r in last_result["results"]: f.write(f"{r}\n")
        messagebox.showinfo("Downloaded", "Saved as prediction_result.txt")

    def copy_to_clipboard():
        if not last_result["results"]:
            messagebox.showerror("Error", "Please predict first"); return
        # Extract just the emojis from all results
        import re as _re
        all_emojis = ""
        for result in last_result["results"]:
            body = _re.sub(r"^\d+\.\s*", "", result).strip()
            emoji_part = body[:body.rfind("(")].strip() if "(" in body else body
            all_emojis += emoji_part + "  "
        root.clipboard_clear()
        root.clipboard_append(all_emojis.strip())
        root.update()
        messagebox.showinfo("Copied!", f"Emojis copied to clipboard!\n\n{all_emojis.strip()}")

    predict_btn = make_button(btn_row, " PREDICT ", predict_emoji, width=12)
    predict_btn.pack(side=LEFT, padx=6, ipady=4)
    make_button(btn_row, " CLEAR ",     clear_prediction,  bg="#718096", width=10).pack(side=LEFT, padx=6, ipady=4)
    make_button(btn_row, " 📋 COPY ",   copy_to_clipboard, bg="#7C3AED", width=10).pack(side=LEFT, padx=6, ipady=4)
    make_button(btn_row, " DOWNLOAD ",  download_result,   bg=ACCENT2,  width=12).pack(side=LEFT, padx=6, ipady=4)


# ================= HISTORY PAGE =================
def show_history():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("History")
    main, cw, ch = make_main_card()

    name = SETTINGS["display_name"] or _logged_user["name"] or "User"

    # Header with person name — like welcome page style
    Label(main, text="📜  Prediction History",
          font=_fe(11), fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(30, 4))
    Label(main, text=f"Showing history for: {name}",
          font=_fs(-1), fg=TEXT_MID, bg=BG_WHITE).pack()
    Frame(main, bg=ACCENT, height=3, width=100).pack(pady=(8, 0))
    Frame(main, bg=BORDER, height=1).pack(fill=X, padx=60, pady=(4, 6))

    # ── Clear History button — always visible, above scroll area ──
    def clear_history():
        open(_history_file(), "w", encoding="utf-8").close()
        messagebox.showinfo("Cleared", "History cleared successfully")
        show_history()

    btn_bar = Frame(main, bg=BG_WHITE)
    btn_bar.pack(fill=X, padx=60, pady=(0, 8))
    make_button(btn_bar, "  🗑️  CLEAR HISTORY  ", clear_history,
                bg=DANGER, width=22).pack(side=RIGHT, ipady=4)

    scroll_outer = Frame(main, bg=BG_WHITE)
    scroll_outer.pack(fill=BOTH, expand=True, padx=60, pady=(0, 10))

    canvas  = Canvas(scroll_outer, bg=BG_WHITE, highlightthickness=0)
    scrollbar = Scrollbar(scroll_outer, orient=VERTICAL, command=canvas.yview)
    sf = Frame(canvas, bg=BG_WHITE)
    sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=sf, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

    try:
        with open(_history_file(), "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines: raise FileNotFoundError

        # Group into blocks
        blocks, block = [], []
        for line in lines:
            if line.strip() == "-" * 50:
                if block: blocks.append(block)
                block = []
            else:
                block.append(line.strip())
        if block: blocks.append(block)

        for block in reversed(blocks):
            card = Frame(sf, bg=BG_WHITE,
                         highlightbackground=ACCENT, highlightthickness=1)
            card.pack(fill=X, pady=6, padx=4)

            for line in block:
                if not line: continue
                is_input = line.startswith("Input")
                row = Frame(card, bg=CARD_ALT if is_input else BG_WHITE)
                row.pack(fill=X, padx=0, pady=0)

                # Label prefix badge
                if is_input:
                    Label(row, text=" INPUT ", font=("Segoe UI", 9, "bold"),
                          fg=BG_WHITE, bg=ACCENT_DARK,
                          padx=6, pady=3).pack(side=LEFT, padx=(10, 6), pady=6)
                else:
                    Label(row, text="  ➤  ", font=("Segoe UI", 11),
                          fg=ACCENT, bg=BG_WHITE).pack(side=LEFT, padx=(10, 2), pady=4)

                # Emoji characters rendered big and clear (colour)
                emoji_chars = [c for c in line
                               if ord(c) > 0x2000 and ord(c) not in (0xFE0F, 0x200D)]
                if emoji_chars and not is_input:
                    for ec in emoji_chars[:5]:
                        _em_18 = _make_emoji_label(row, ec, 26, BG_WHITE)
                        _em_18.pack(side=LEFT, padx=2)

                # Full line text
                Label(row, text=line,
                      font=_fs(-1 if is_input else 0),
                      fg=TEXT_DARK if is_input else TEXT_MID,
                      bg=CARD_ALT if is_input else BG_WHITE,
                      justify=LEFT, wraplength=680).pack(side=LEFT, padx=6, pady=4)

    except FileNotFoundError:
        Label(sf, text="No prediction history found yet.",
              font=("Segoe UI", 14, "bold"), fg=TEXT_LIGHT, bg=BG_WHITE).pack(pady=40)


# ================= GRAPH PAGE =================
def show_graph():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("Graph")
    main, cw, ch = make_main_card()

    # ── Header ───────────────────────────────────────────────
    hdr = Frame(main, bg=ACCENT_DARK, height=80)
    hdr.pack(fill=X)
    hdr.pack_propagate(False)
    Label(hdr, text="📊  Prediction Statistics",
          font=_fe(7),
          fg="white", bg=ACCENT_DARK).pack(side=LEFT, padx=30, pady=18)

    # ── Read history ─────────────────────────────────────────
    import unicodedata, re as _re_graph

    def _extract_emojis(text):
        """Extract all emoji characters from a string using unicode category detection."""
        # Match emoji Unicode blocks: emoticons, misc symbols, transport, food, etc.
        emoji_pattern = _re_graph.compile(
            "[\U0001F300-\U0001F9FF"   # misc symbols & pictographs, emoticons, transport
            "\U00002600-\U000027BF"    # misc symbols (☀️ ☕ ⭐ etc)
            "\U0001FA00-\U0001FA9F"    # chess pieces, etc
            "\U00002700-\U000027BF"    # dingbats
            "\U0001F1E0-\U0001F1FF"    # flags
            "]+",
            flags=_re_graph.UNICODE
        )
        return emoji_pattern.findall(text)

    emoji_count = {}
    total_predictions = 0

    try:
        with open(_history_file(), "r", encoding="utf-8") as f:
            lines = f.readlines()
        for line in lines:
            if "Input" in line:
                total_predictions += 1
            for em in _extract_emojis(line):
                # Split combined sequences into individual chars where each is an emoji
                for ch in em:
                    cat = unicodedata.category(ch)
                    # Skip variation selectors and combining marks
                    if cat in ("Mn", "Cf"):
                        continue
                    emoji_count[ch] = emoji_count.get(ch, 0) + 1
    except Exception:
        pass

    # ── Clear history button — always visible above scroll ──
    def _clear_hist_graph():
        open(_history_file(), "w", encoding="utf-8").close()
        messagebox.showinfo("Cleared", "History cleared!")
        show_graph()

    clr_bar = Frame(main, bg=BG_WHITE)
    clr_bar.pack(fill=X, padx=40, pady=(6, 0))
    make_button(clr_bar, "  🗑️  Clear History  ", _clear_hist_graph,
                bg=DANGER, width=22).pack(side=RIGHT, ipady=4)

    # ── Scrollable body ──────────────────────────────────────
    scroll_outer = Frame(main, bg=BG_WHITE)
    scroll_outer.pack(fill=BOTH, expand=True)
    scroll_canvas = Canvas(scroll_outer, bg=BG_WHITE, highlightthickness=0)
    scroll_bar = Scrollbar(scroll_outer, orient=VERTICAL, command=scroll_canvas.yview)
    sf = Frame(scroll_canvas, bg=BG_WHITE)
    sf.bind("<Configure>", lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
    win_id = scroll_canvas.create_window((0, 0), window=sf, anchor="nw")
    scroll_canvas.configure(yscrollcommand=scroll_bar.set)
    scroll_canvas.pack(side=LEFT, fill=BOTH, expand=True)
    scroll_bar.pack(side=RIGHT, fill=Y)
    scroll_canvas.bind("<MouseWheel>", lambda e: scroll_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
    # Also bind children of sf so mouse-wheel works everywhere on the page
    def _bind_mousewheel(widget):
        widget.bind("<MouseWheel>", lambda e: scroll_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        for child in widget.winfo_children():
            _bind_mousewheel(child)
    sf.bind("<Configure>", lambda e: (
        scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")),
        scroll_canvas.itemconfig(win_id, width=scroll_canvas.winfo_width())
    ))
    scroll_canvas.bind("<Configure>", lambda e: scroll_canvas.itemconfig(win_id, width=e.width))

    # ── Stats row ─────────────────────────────────────────────
    stats_row = Frame(sf, bg=BG_WHITE)
    stats_row.pack(fill=X, padx=40, pady=(20, 10))

    def stat_card(parent, value, label, color, is_emoji=False):
        c = Frame(parent, bg=color, width=180, height=90)
        c.pack(side=LEFT, padx=8)
        c.pack_propagate(False)
        if is_emoji and value != "–":
            em = _make_emoji_label(c, str(value), 34, color)
            em.pack(pady=(8, 0))
        else:
            Label(c, text=str(value), font=("Segoe UI", 28, "bold"),
                  fg="white", bg=color).pack(pady=(10, 0))
        Label(c, text=label, font=("Segoe UI", 10),
              fg="white", bg=color).pack()

    top_emoji = max(emoji_count, key=emoji_count.get) if emoji_count else "–"
    unique    = len(emoji_count)

    stat_card(stats_row, total_predictions, "Total Predictions", ACCENT_DARK)
    stat_card(stats_row, unique,            "Unique Emojis Used", ACCENT2)
    stat_card(stats_row, top_emoji,         "Most Used Emoji",   "#F59E0B", is_emoji=True)
    stat_card(stats_row, f"{min(emoji_count.values()) if emoji_count else 0}–{max(emoji_count.values()) if emoji_count else 0}",
              "Count Range", "#8B5CF6")

    # ── Tab buttons: Bar / Pie ───────────────────────────────
    tab_row = Frame(sf, bg=BG_WHITE)
    tab_row.pack(fill=X, padx=40, pady=(8, 0))

    active_tab = {"val": "bar"}

    tab_bar = Button(tab_row, text="  📊  Bar Chart  ",
                     font=("Segoe UI Emoji", 11, "bold"),
                     bg=ACCENT, fg="white", relief=FLAT,
                     padx=10, pady=6, cursor="hand2")
    tab_bar.pack(side=LEFT, padx=(0, 4))

    tab_pie = Button(tab_row, text="  🥧  Pie Chart  ",
                     font=("Segoe UI Emoji", 11),
                     bg="#EDF2F7", fg=TEXT_DARK, relief=FLAT,
                     padx=10, pady=6, cursor="hand2")
    tab_pie.pack(side=LEFT)

    # ── Chart + Top list side by side ─────────────────────────
    body = Frame(sf, bg=BG_WHITE)
    body.pack(fill=X, padx=40, pady=(8, 20))

    # Left: chart area (bar or pie)
    chart_frame = Frame(body, bg=BG_WHITE,
                        highlightbackground=BORDER, highlightthickness=1)
    chart_frame.pack(side=LEFT, fill=X, expand=True, padx=(0, 10))

    chart_title = Label(chart_frame, text="Top Emojis — Bar Chart",
          font=("Segoe UI", 12, "bold"), fg=TEXT_DARK, bg=BG_WHITE)
    chart_title.pack(pady=(12, 4))
    Frame(chart_frame, bg=BORDER, height=1).pack(fill=X, padx=16)

    chart = Canvas(chart_frame, bg="#F7FAFC", highlightthickness=0, height=360)
    chart.pack(fill=X, padx=12, pady=12)

    # ── BAR CHART ────────────────────────────────────────────
    _bar_emoji_labels = []   # keep references alive — prevents garbage collection

    def draw_bar(event=None):
        chart.delete("all")
        _bar_emoji_labels.clear()
        w = chart.winfo_width()
        h = chart.winfo_height()
        if w < 10 or h < 10 or not emoji_count:
            chart.create_text(w//2, h//2,
                text="No data yet. Make some predictions first!",
                font=("Segoe UI", 13), fill=TEXT_LIGHT, justify=CENTER)
            return
        top6  = sorted(emoji_count.items(), key=lambda x: x[1], reverse=True)[:6]
        mx    = max(c for _, c in top6)
        n     = len(top6)
        pad_l = 40
        pad_r = 20
        btm   = h - 60
        top_y = 40
        chart_w = w - pad_l - pad_r
        bar_w = max(20, min(70, chart_w // n - 16))
        total_bars_w = n * bar_w
        gap   = max(8, (chart_w - total_bars_w) // (n + 1))

        # Gridlines + Y-axis labels
        for i in range(1, 5):
            y = btm - int((i / 4) * (btm - top_y))
            chart.create_line(pad_l, y, w - pad_r, y,
                              fill="#E2E8F0", dash=(4, 4))
            y_val = round((i / 4) * mx)
            chart.create_text(pad_l - 6, y, text=str(y_val),
                              font=("Segoe UI", 9), fill=TEXT_LIGHT, anchor="e")

        colors = [ACCENT, ACCENT2, "#F59E0B", "#8B5CF6", "#EF4444", "#EC4899"]
        for i, (emoji, count) in enumerate(top6):
            x0  = pad_l + gap + i * (bar_w + gap)
            x1  = x0 + bar_w
            bh  = max(4, int((count / mx) * (btm - top_y)))
            y0  = btm - bh
            col = colors[i % len(colors)]
            cx  = x0 + bar_w // 2
            # Drop shadow
            chart.create_rectangle(x0+3, y0+3, x1+3, btm+3,
                                   fill="#E2E8F0", outline="")
            # Main bar
            chart.create_rectangle(x0, y0, x1, btm, fill=col, outline="")
            # Left highlight strip (only if bar is wide enough)
            if bar_w > 16:
                chart.create_rectangle(x0, y0, x0+6, btm,
                                       fill=ACCENT_DARK, outline="")
            # Count label — placed inside bar if tall enough, else above
            if bh >= 28:
                chart.create_text(cx, y0 + 14, text=str(count),
                                  font=("Segoe UI", 10, "bold"), fill="white")
            else:
                chart.create_text(cx, max(top_y - 2, y0 - 14), text=str(count),
                                  font=("Segoe UI", 10, "bold"), fill=ACCENT_DARK)
            # Emoji label — stored in list to prevent garbage collection
            em_lbl = _make_emoji_label(chart, emoji, 22, "#F7FAFC")
            _bar_emoji_labels.append(em_lbl)
            chart.create_window(cx, btm + 30, window=em_lbl)
        # X-axis baseline
        chart.create_line(pad_l, btm, w - pad_r, btm, fill=BORDER, width=2)

    # ── PIE CHART ────────────────────────────────────────────
    def draw_pie(event=None):
        chart.delete("all")
        w = chart.winfo_width()
        h = chart.winfo_height()
        if w < 10 or h < 10 or not emoji_count:
            chart.create_text(w//2, h//2,
                text="No data yet. Make some predictions first!",
                font=("Segoe UI", 13), fill=TEXT_LIGHT, justify=CENTER)
            return

        top6   = sorted(emoji_count.items(), key=lambda x: x[1], reverse=True)[:6]
        total  = sum(c for _, c in top6)
        colors = [ACCENT, ACCENT2, "#F59E0B", "#8B5CF6", "#EF4444", "#EC4899"]

        # Pie position
        cx, cy = w // 2 - 60, h // 2
        r = min(cx, cy) - 30

        import math
        start = 0.0
        slices = []
        for i, (emoji, count) in enumerate(top6):
            extent = (count / total) * 360
            col    = colors[i % len(colors)]
            chart.create_arc(cx-r, cy-r, cx+r, cy+r,
                             start=start, extent=extent,
                             fill=col, outline="white", width=2)
            # Label angle
            mid_angle = math.radians(start + extent / 2)
            lx = cx + (r * 0.65) * math.cos(mid_angle)
            ly = cy - (r * 0.65) * math.sin(mid_angle)
            pct = round((count / total) * 100)
            if pct >= 8:
                chart.create_text(lx, ly, text=f"{pct}%",
                                  font=("Segoe UI", 9, "bold"),
                                  fill="white")
            slices.append((emoji, count, col, pct))
            start += extent

        # Legend on right side
        lx_start = cx + r + 20
        for i, (emoji, count, col, pct) in enumerate(slices):
            ly = 30 + i * 34
            chart.create_rectangle(lx_start, ly, lx_start+16, ly+16,
                                   fill=col, outline="")
            em_lbl2 = _make_emoji_label(chart, emoji, 18, "#F7FAFC")
            chart.create_window(lx_start+24, ly+8, window=em_lbl2, anchor=W)
            chart.create_text(lx_start+48, ly+8,
                              text=f"{count}x ({pct}%)",
                              font=("Segoe UI", 10),
                              fill=TEXT_MID, anchor=W)

    # ── Tab switching ─────────────────────────────────────────
    def show_bar():
        active_tab["val"] = "bar"
        tab_bar.config(bg=ACCENT, fg="white", font=("Segoe UI Emoji", 11, "bold"))
        tab_pie.config(bg="#EDF2F7", fg=TEXT_DARK, font=("Segoe UI Emoji", 11))
        chart_title.config(text="Top Emojis — Bar Chart")
        chart.delete("all")
        root.after(50, draw_bar)

    def show_pie():
        active_tab["val"] = "pie"
        tab_pie.config(bg=ACCENT, fg="white", font=("Segoe UI Emoji", 11, "bold"))
        tab_bar.config(bg="#EDF2F7", fg=TEXT_DARK, font=("Segoe UI Emoji", 11))
        chart_title.config(text="Top Emojis — Pie Chart")
        chart.delete("all")
        root.after(50, draw_pie)

    tab_bar.config(command=show_bar)
    tab_pie.config(command=show_pie)

    # Draw bar chart by default
    chart.bind("<Configure>", lambda e: draw_bar() if active_tab["val"]=="bar" else draw_pie())
    root.after(150, draw_bar)

    # Right: top 10 leaderboard list
    list_frame = Frame(body, bg=BG_WHITE, width=260,
                       highlightbackground=BORDER, highlightthickness=1)
    list_frame.pack(side=LEFT, fill=Y, padx=(10, 0))
    list_frame.pack_propagate(False)

    Label(list_frame, text="🏆  Top Emojis",
          font=("Segoe UI Emoji", 12, "bold"),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(12, 4))
    Frame(list_frame, bg=BORDER, height=1).pack(fill=X, padx=12)

    if emoji_count:
        top10 = sorted(emoji_count.items(), key=lambda x: x[1], reverse=True)[:10]
        medals = ["🥇","🥈","🥉"]
        for idx, (emoji, count) in enumerate(top10):
            row = Frame(list_frame,
                        bg=CARD_ALT if idx % 2 == 0 else BG_WHITE)
            row.pack(fill=X, padx=8, pady=1)
            rank = medals[idx] if idx < 3 else f"  {idx+1}."
            Label(row, text=rank,
                  font=("Segoe UI Emoji", 11),
                  fg=TEXT_DARK,
                  bg=CARD_ALT if idx % 2 == 0 else BG_WHITE,
                  width=4).pack(side=LEFT, pady=6)
            Label(row, text=emoji,
                  font=("Segoe UI Emoji", 18),
                  fg="#1a1a1a",
                  bg=CARD_ALT if idx % 2 == 0 else BG_WHITE).pack(side=LEFT, padx=4)
            Label(row, text=f"{count} times",
                  font=("Segoe UI", 10),
                  fg=TEXT_MID,
                  bg=CARD_ALT if idx % 2 == 0 else BG_WHITE).pack(side=LEFT, padx=8)
    else:
        Label(list_frame, text="No data yet",
              font=("Segoe UI", 11), fg=TEXT_LIGHT,
              bg=BG_WHITE).pack(pady=40)

    # Clear history button — reuse the one above scroll
    def clear_history():
        _clear_hist_graph()

# ================= ABOUT PAGE =================
def show_about():
    clear_screen()
    root.configure(bg=BG_LIGHT)
    set_background()
    make_sidebar("About")
    main, cw, ch = make_main_card()

    Label(main, text="About ", font=("Segoe UI", 26, "bold"),
          fg=TEXT_DARK, bg=BG_WHITE).pack(pady=(30, 4))
    Frame(main, bg=ACCENT, height=3, width=80).pack()
    Frame(main, bg=BORDER, height=1).pack(fill=X, padx=60, pady=14)

    body = Frame(main, bg=BG_WHITE)
    body.pack(fill=BOTH, expand=True, padx=50)

    # ── Left: text ──
    left_col = Frame(body, bg=BG_WHITE)
    left_col.pack(side=LEFT, fill=BOTH, expand=True, pady=10)

    about_text = (
        "AI Based Semantic Text To Emoji Translator\n\n"
        "This project uses Natural Language Processing and\n"
        "semantic keyword analysis to understand user text\n"
        "and recommend the most relevant emojis.\n\n"
        "✅  Top 3 Emoji Suggestions\n"
        "✅  AI Based Semantic Prediction\n"
        "✅  Prediction History\n"
        "✅  Emoji Statistics Graph\n"
        "✅  Download Result Feature\n\n"
        "Technologies Used:\n"
        "Python  ·  Tkinter  ·  NLP\n"
        "Machine Learning  ·  Pickle Model"
    )
    Label(left_col, text=about_text, font=("Segoe UI", 13),
          fg=TEXT_DARK, bg=BG_WHITE, justify=LEFT).pack(anchor=NW)

    # ── Right: large image only (no names) ──
    right_col = Frame(body, bg=BG_WHITE)
    right_col.pack(side=LEFT, padx=30, pady=10)

    try:
        # Large image — fill the right column
        about_img = Image.open("assets/about.png").resize((360, 360))
        about_photo = ImageTk.PhotoImage(about_img)
        lbl = Label(right_col, image=about_photo, bg=BG_WHITE)
        lbl.image = about_photo
        lbl.pack()
    except Exception:
        Label(right_col, text="🖼️", font=("Segoe UI Emoji", 80),
              bg=BG_WHITE).pack(pady=20)


# ================= RUN =================
show_welcome()
root.mainloop()