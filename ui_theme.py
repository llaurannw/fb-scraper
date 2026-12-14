"""Tampilan bersama untuk Streamlit UI scraper.

Dipakai di app.py:

    from ui_theme import apply_theme
    apply_theme("youtube", "YouTube Scraper", "Ambil video & komentar YouTube ke Excel.")

Variabel environment:
    HUB_URL  -> link "Semua scraper" di header (contoh: "/" atau "https://scraper.domain.com").
                Kosongkan untuk menyembunyikan link (misal saat jalan lokal sendirian).
"""

import os

import streamlit as st

PLATFORMS = {
    "youtube": {
        "accent": "#E11D2E",
        "gradient": "linear-gradient(135deg, #FF3B3B 0%, #C4111F 100%)",
        "icon": (
            '<svg viewBox="0 0 24 24" fill="none"><rect x="2" y="5" width="20" height="14" rx="4" '
            'fill="#fff"/><path d="M10 9l5 3-5 3V9z" fill="#E11D2E"/></svg>'
        ),
    },
    "instagram": {
        "accent": "#D62976",
        "gradient": "linear-gradient(135deg, #FEDA75 0%, #FA7E1E 25%, #D62976 55%, #962FBF 80%, #4F5BD5 100%)",
        "icon": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="3" '
            'width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" '
            'r="1" fill="#fff" stroke="none"/></svg>'
        ),
    },
    "threads": {
        "accent": "#111111",
        "gradient": "linear-gradient(135deg, #2B2B2B 0%, #000000 100%)",
        "icon": (
            '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round">'
            '<path d="M16.5 11.2c-.4-2.6-2.1-3.9-4.4-3.9-2.6 0-4.3 1.8-4.3 4.6 0 2.9 1.8 4.7 4.4 4.7 '
            '2 0 3.4-1.1 3.4-2.7 0-1.7-1.6-2.6-3.6-2.5-1.6.1-2.6.9-2.5 2 .1 1 1.1 1.6 2.3 1.5 2.4-.2 '
            '3.3-2.4 3.3-5"/><path d="M12 21c5 0 9-3.6 9-9s-4-9-9-9-9 3.6-9 9 4 9 9 9z"/></svg>'
        ),
    },
    "facebook": {
        "accent": "#1877F2",
        "gradient": "linear-gradient(135deg, #3B8CFF 0%, #0D5BD8 100%)",
        "icon": (
            '<svg viewBox="0 0 24 24"><path fill="#fff" d="M13.5 21v-7.5h2.6l.4-3h-3V8.6c0-.9.3-1.5 '
            '1.5-1.5h1.6V4.4c-.3 0-1.2-.1-2.3-.1-2.3 0-3.9 1.4-3.9 4v2.2H7.8v3h2.6V21h3.1z"/></svg>'
        ),
    },
}

_CSS = """
<style>
#MainMenu, footer, [data-testid="stDecoration"], .stDeployButton,
[data-testid="stAppDeployButton"] { display: none !important; }

html, body, [class*="css"] { -webkit-font-smoothing: antialiased; }

.block-container { padding-top: 2rem !important; max-width: 820px; }

.scr-hero {
    background: __GRADIENT__;
    border-radius: 20px;
    padding: 26px 28px;
    color: #fff;
    display: flex;
    align-items: center;
    gap: 18px;
    margin-bottom: 1.6rem;
    box-shadow: 0 12px 30px -12px rgba(15, 23, 42, .35);
    position: relative;
}
.scr-hero .scr-icon {
    width: 58px; height: 58px; flex: 0 0 58px;
    border-radius: 16px;
    background: rgba(255, 255, 255, .18);
    display: flex; align-items: center; justify-content: center;
    backdrop-filter: blur(4px);
}
.scr-hero .scr-icon svg { width: 34px; height: 34px; }
.scr-hero h1 {
    color: #fff !important; font-size: 1.75rem !important; font-weight: 800 !important;
    margin: 0 !important; padding: 0 !important; line-height: 1.15 !important;
}
.scr-hero p { margin: 4px 0 0 0; opacity: .9; font-size: .95rem; }
.scr-hero a.scr-back {
    position: absolute; top: 14px; right: 16px;
    color: #fff !important; text-decoration: none !important;
    font-size: .8rem; font-weight: 600;
    background: rgba(255, 255, 255, .18);
    padding: 5px 12px; border-radius: 999px;
}
.scr-hero a.scr-back:hover { background: rgba(255, 255, 255, .3); }

h2, h3 { font-weight: 700 !important; letter-spacing: -.01em; }
[data-testid="stHeading"] h2 {
    font-size: 1.15rem !important;
    padding-top: .6rem !important;
    border-left: 4px solid __ACCENT__;
    padding-left: .6rem !important;
}

div[data-testid="stTextInput"] > label, div[data-testid="stTextArea"] > label,
div[data-testid="stNumberInput"] > label, div[data-testid="stFileUploader"] > label {
    font-weight: 600 !important;
}
textarea, input { border-radius: 10px !important; }

.stButton > button, .stDownloadButton > button {
    border-radius: 10px !important; font-weight: 600 !important;
    padding: .55rem 1.1rem !important;
    transition: transform .08s ease, box-shadow .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 16px -8px rgba(15, 23, 42, .45);
}

[data-testid="stTabs"] button[role="tab"] { font-weight: 600; }
[data-testid="stExpander"] { border-radius: 12px !important; }
[data-testid="stAlert"] { border-radius: 12px !important; }
[data-testid="stMetric"] {
    background: #fff; border: 1px solid #E5E7EB; border-radius: 12px; padding: 10px 14px;
}
</style>
"""


def apply_theme(platform: str, title: str, subtitle: str = "") -> None:
    """Pasang CSS + header bergaya untuk platform tertentu."""
    cfg = PLATFORMS[platform]
    css = _CSS.replace("__GRADIENT__", cfg["gradient"]).replace("__ACCENT__", cfg["accent"])
    st.markdown(css, unsafe_allow_html=True)

    hub_url = os.getenv("HUB_URL", "").strip()
    back = f'<a class="scr-back" href="{hub_url}" target="_self">&larr; Semua scraper</a>' if hub_url else ""
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f'<div class="scr-hero">{back}<div class="scr-icon">{cfg["icon"]}</div>'
        f"<div><h1>{title}</h1>{sub}</div></div>",
        unsafe_allow_html=True,
    )


def can_open_local_browser() -> bool:
    """True kalau mesin ini bisa membuka jendela browser (bukan server tanpa layar)."""
    import sys

    if os.getenv("DISABLE_BROWSER_LOGIN", "").lower() in ("1", "true", "yes"):
        return False
    if sys.platform.startswith("win") or sys.platform == "darwin":
        return True
    return bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"))
