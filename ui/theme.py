"""The dark violet design, its QPalette, line icons and the app logo.

Shared by the app and the installer so both look the same. Fonts are the ones every
Windows 10/11 has: Segoe UI (text), Consolas (captions), Bahnschrift (wordmark, numbers).
"""
from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer

FONT, MONO, DISPLAY = "Segoe UI", "Consolas", "Bahnschrift"

THEMES: dict[str, dict] = {
    "violet": {
        "bg": "#0F0E13", "side": "#111015", "line": "#221F29", "card": "#17161C", "input": "#131217",
        "border": "#2A2731", "btn": "#1C1B22", "btn_border": "#34313C", "popup": "#1C1A23",
        "text": "#ECE9F2", "muted": "#A9A4B5", "faint": "#6F6A7A",
        "accent": "#8B5CF6", "accent2": "#C084FC", "accent_light": "#C9B6FF", "accent_soft": "#231C38",
        "accent_border": "#5D45A3", "accent_text": "#FFFFFF",
        "primary": "#4B2A8F", "primary_hover": "#5A34A8", "primary_border": "#7653D6", "primary_text": "#EFE8FF",
        "selection": "#3A2D63", "changed": "#33275A", "chosen": "#1D4430",
        "green": "#3FD47A", "warn": "#F2B24C", "warn_bg": "#2A2314", "danger": "#F07070", "danger_bg": "#3A1D22",
        "radius": 14, "r_small": 9,
    },
}
DEFAULT_THEME = "violet"


def palette(name: str = DEFAULT_THEME) -> QPalette:
    t = THEMES[name]
    p = QPalette()
    c = QColor
    p.setColor(QPalette.Window, c(t["bg"]))
    p.setColor(QPalette.WindowText, c(t["text"]))
    p.setColor(QPalette.Base, c(t["input"]))
    p.setColor(QPalette.AlternateBase, c(t["card"]))
    p.setColor(QPalette.Text, c(t["text"]))
    p.setColor(QPalette.Button, c(t["btn"]))
    p.setColor(QPalette.ButtonText, c(t["text"]))
    p.setColor(QPalette.Highlight, c(t["selection"]))
    p.setColor(QPalette.HighlightedText, c(t["text"]))
    p.setColor(QPalette.ToolTipBase, c(t["popup"]))
    p.setColor(QPalette.ToolTipText, c(t["text"]))
    p.setColor(QPalette.PlaceholderText, c(t["faint"]))
    p.setColor(QPalette.Link, c(t["accent_light"]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, c(t["faint"]))
    return p


def stylesheet(name: str = DEFAULT_THEME) -> str:
    t = THEMES[name]
    r, rs = t["radius"], t["r_small"]
    grad = f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['accent']}, stop:1 {t['accent2']})"
    return f"""
    * {{ font-family: '{FONT}'; }}
    QWidget {{ color: {t['text']}; font-size: 10pt; }}
    QMainWindow, QDialog, #Root {{ background: {t['bg']}; }}
    QMainWindow#Frameless {{ border: 1px solid {t['border']}; }}
    QToolTip {{ background: {t['popup']}; color: {t['text']}; border: 1px solid {t['border']}; padding: 6px 8px; }}
    QLabel {{ background: transparent; }}

    #Header {{ background: {t['bg']}; border-bottom: 1px solid {t['line']}; }}
    #Side {{ background: {t['side']}; border-right: 1px solid {t['line']}; }}
    #SideScroll, #SideInner {{ background: {t['side']}; border: none; }}
    #Bottom {{ background: {t['bg']}; border-top: 1px solid {t['line']}; }}
    #Word {{ font-family: '{DISPLAY}'; font-size: 15pt; font-weight: 700; letter-spacing: 4px; }}
    #Caption {{ font-family: '{MONO}'; font-size: 9pt; font-weight: 700; color: {t['muted']}; letter-spacing: 1px; }}
    #MonoSmall {{ font-family: '{MONO}'; font-size: 9pt; color: {t['faint']}; }}
    #MonoVal {{ font-family: '{MONO}'; font-size: 9.5pt; color: {t['text']}; }}
    #Title {{ font-size: 20pt; font-weight: 600; }}
    #H1 {{ font-size: 17pt; font-weight: 600; }}
    #Lead, #Muted {{ color: {t['muted']}; }}
    #Lead {{ font-size: 10.5pt; }}
    #Faint {{ color: {t['faint']}; font-size: 9pt; }}
    #Big {{ font-family: '{DISPLAY}'; font-size: 25pt; font-weight: 700; }}
    #BigAccent {{ font-family: '{DISPLAY}'; font-size: 25pt; font-weight: 700; color: {t['accent_light']}; }}
    #BigPercent {{ font-family: '{DISPLAY}'; font-size: 34pt; font-weight: 700; color: {t['accent_light']}; }}
    #Message {{ color: {t['muted']}; }}
    #Message[kind="error"] {{ color: {t['danger']}; }}
    #Card {{ background: {t['card']}; border: 1px solid {t['border']}; border-radius: {r}px; }}
    #Warn {{ color: {t['warn']}; background: {t['warn_bg']}; border-radius: {rs}px; padding: 7px 10px; font-size: 9pt; }}
    #Hint {{ color: {t['muted']}; padding: 2px 2px; font-size: 9pt; }}

    #Option {{ background: {t['input']}; border: 1px solid {t['border']}; border-radius: 12px; }}
    #Option:hover {{ border-color: {t['btn_border']}; }}
    #Option[selected="true"] {{ background: {t['accent_soft']}; border: 1px solid {t['accent_border']}; }}
    #OptionTitle {{ font-size: 10.5pt; font-weight: 600; }}
    #OptionDesc {{ font-size: 9pt; color: {t['muted']}; }}
    #Seg {{ background: {t['btn_border']}; border-radius: 1px; }}
    #Seg[on="true"] {{ background: {t['accent']}; }}

    QPlainTextEdit, QTextEdit {{
        background: {t['input']}; color: {t['text']}; border: 1px solid {t['line']}; border-radius: 10px;
        padding: 10px 12px; font-size: 11pt; selection-background-color: {t['selection']}; selection-color: {t['text']};
    }}
    QPlainTextEdit:focus, QTextEdit:focus {{ border: 1px solid {t['accent_border']}; }}
    QLineEdit {{
        background: {t['input']}; color: {t['text']}; border: 1px solid {t['btn_border']}; border-radius: {rs}px;
        padding: 8px 10px; selection-background-color: {t['selection']};
    }}
    QLineEdit:focus {{ border-color: {t['accent_border']}; }}

    QComboBox {{
        background: {t['btn']}; color: {t['text']}; border: 1px solid {t['btn_border']}; border-radius: {rs}px;
        padding: 7px 12px; min-height: 18px;
    }}
    QComboBox:hover, QComboBox:on {{ border-color: {t['accent_border']}; }}
    QComboBox:disabled {{ color: {t['faint']}; }}
    QComboBox::drop-down {{ border: none; width: 26px; }}
    QComboBox::down-arrow {{ image: url(__ARROW__); width: 12px; height: 12px; }}
    QComboBox QAbstractItemView {{
        background: {t['popup']}; color: {t['text']}; border: 1px solid {t['border']};
        selection-background-color: {t['selection']}; selection-color: {t['text']}; outline: none; padding: 4px;
    }}
    QComboBoxPrivateContainer {{ background: {t['popup']}; border: 1px solid {t['border']}; }}
    QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 0 10px; color: {t['text']}; }}
    QComboBox QAbstractItemView::item:selected {{ background: {t['selection']}; color: {t['text']}; }}

    QPushButton {{
        background: {t['btn']}; color: {t['text']}; border: 1px solid {t['btn_border']}; border-radius: {rs}px;
        padding: 7px 14px; font-weight: 600;
    }}
    QPushButton:hover {{ border-color: {t['accent_border']}; }}
    QPushButton:pressed {{ background: {t['accent_soft']}; }}
    QPushButton:disabled {{ color: {t['faint']}; border-color: {t['line']}; }}
    QPushButton#Icon {{ padding: 7px; }}
    QPushButton#Soft, QPushButton#Toggle:checked {{
        background: {t['accent_soft']}; border-color: {t['accent_border']}; color: {t['accent_light']};
    }}
    QPushButton#Nav {{
        background: transparent; border: 1px solid transparent; text-align: left; padding: 8px 11px;
        font-size: 11pt; font-weight: 500; border-radius: 10px;
    }}
    QPushButton#Nav:hover {{ background: #18161E; }}
    QPushButton#Nav:checked {{ background: #1D1A26; border-color: #2F2A3D; color: {t['accent_light']}; font-weight: 600; }}
    QPushButton#Lang {{ background: transparent; border: none; color: {t['faint']}; font-family: '{MONO}';
                        font-weight: 700; padding: 4px 6px; }}
    QPushButton#Lang:hover {{ color: {t['muted']}; }}
    QPushButton#Lang:checked {{ color: {t['text']}; }}
    QPushButton#Win {{ background: transparent; border: none; border-radius: 6px; padding: 7px; }}
    QPushButton#Win:hover {{ background: {t['btn']}; }}
    QPushButton#Close {{ background: transparent; border: none; border-radius: 6px; padding: 7px; }}
    QPushButton#Close:hover {{ background: #C42B3A; }}
    QPushButton#Primary {{
        background: {t['primary']}; border: 1px solid {t['primary_border']}; color: {t['primary_text']};
        font-size: 11pt; padding: 11px 26px; border-radius: 10px;
    }}
    QPushButton#Primary:hover {{ background: {t['primary_hover']}; }}
    QPushButton#Primary:disabled {{ background: {t['btn']}; border-color: {t['line']}; color: {t['faint']}; }}
    QPushButton#Secondary {{ font-size: 11pt; padding: 11px 22px; border-radius: 10px; color: {t['muted']}; }}
    QPushButton#Secondary:hover {{ color: {t['text']}; }}
    QPushButton#Ghost {{ background: transparent; border: 1px solid transparent; color: {t['muted']}; }}
    QPushButton#Ghost:hover {{ color: {t['text']}; }}

    QProgressBar {{ background: #24212C; border: none; border-radius: 2px; max-height: 4px; min-height: 4px;
                    text-align: center; color: transparent; }}
    QProgressBar::chunk {{ border-radius: 2px; background: {grad}; }}

    QCheckBox, QRadioButton {{ spacing: 9px; background: transparent; }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 16px; height: 16px; border: 1px solid {t['faint']}; background: {t['input']};
    }}
    QCheckBox::indicator {{ border-radius: 4px; }}
    QRadioButton::indicator {{ border-radius: 9px; }}
    QCheckBox::indicator:checked {{ background: {t['accent']}; border-color: {t['accent']}; image: url(__CHECK__); }}
    QRadioButton::indicator:checked {{ background: {t['input']}; border: 5px solid {t['accent']}; width: 8px; height: 8px; }}

    QMenu {{ background: {t['popup']}; color: {t['text']}; border: 1px solid {t['border']}; padding: 6px; }}
    QMenu::item {{ padding: 7px 24px 7px 12px; border-radius: 6px; background: transparent; }}
    QMenu::item:selected {{ background: {t['selection']}; color: {t['text']}; }}
    QMenu::item:disabled {{ color: {t['faint']}; }}
    QMenu::separator {{ height: 1px; background: {t['border']}; margin: 5px 8px; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 3px; }}
    QScrollBar::handle:vertical {{ background: {t['btn_border']}; border-radius: 4px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['faint']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    QMessageBox {{ background: {t['bg']}; }}
    QMessageBox QPushButton {{ min-width: 80px; }}
    """


# --------------------------------------------------------------------- icons
# Minimal 24x24 line icons (drawn for this app), stroke colour filled in at runtime.
_ICONS = {
    "open": '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2h7.5A2.5 2.5 0 0 1 21 9.5v8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>',
    "paste": '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4.5V3.5h6v1"/><path d="M9 10h6M9 14h6M9 18h3"/>',
    "clear": '<path d="M6 6l12 12M18 6L6 18"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    "save": '<path d="M12 4v11"/><path d="M7.5 10.5L12 15l4.5-4.5"/><path d="M5 19h14"/>',
    "highlight": '<path d="M4 20h7"/><path d="M14.5 4.5l5 5L11 18H6v-5z"/>',
    "refresh": '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.1-2.4 3.6"/><path d="M12 17.2v.3"/>',
    "download": '<path d="M12 4v11"/><path d="M7.5 10.5L12 15l4.5-4.5"/><path d="M5 19h14"/>',
    "arrow": '<path d="M6 9l6 6 6-6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "folder": '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2h7.5A2.5 2.5 0 0 1 21 9.5v8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>',
    "history": '<path d="M4 12a8 8 0 1 0 2.5-5.8"/><path d="M4 4v4h4"/><path d="M12 8v4l3 2"/>',
    "academic": '<path d="M3 9l9-5 9 5-9 5-9-5z"/><path d="M7 11.5V16c0 1.5 2.5 3 5 3s5-1.5 5-3v-4.5"/><path d="M21 9v6"/>',
    "official": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/><path d="M3 13h18"/>',
    "neutral": '<path d="M4 6h16M4 12h16M4 18h10"/>',
    "colloquial": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 10h8"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "min": '<path d="M6 12h12"/>',
    "max": '<rect x="6" y="6" width="12" height="12" rx="1"/>',
    "restore": '<rect x="5" y="9" width="10" height="10" rx="1"/><path d="M9 9V6a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1h-3"/>',
    "close": '<path d="M7 7l10 10M17 7L7 17"/>',
}


def icon_svg(name: str, color: str, width: float = 1.8) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg>')


def _render(svg: str, size: int, scales=(1, 2)) -> QIcon:
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    ic = QIcon()
    for scale in scales:
        pm = QPixmap(size * scale, size * scale)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        renderer.render(p, QRectF(0, 0, size * scale, size * scale))
        p.end()
        pm.setDevicePixelRatio(scale)
        ic.addPixmap(pm)
    return ic


def icon(name: str, color: str, size: int = 18) -> QIcon:
    return _render(icon_svg(name, color), size)


# ---------------------------------------------------------------------- logo
def logo_svg(theme: str = DEFAULT_THEME) -> str:
    """'Fingerprint': loops of a fingerprint, each broken like words on a line."""
    t = THEMES[theme]
    rings = [(4.5, 44, 38, "40"), (9.5, 48, 41, "8 3 18 3 6 3"), (14.5, 50, 44, "12 3 5 3 16 3 9 3"),
             (19.5, 46, 50, "7 3 14 3 5 3 11 3 9 3")]
    paths = "".join(
        f'<path d="M{32 - r} {ly} L{32 - r} 34 A{r} {r} 0 0 1 {32 + r} 34 L{32 + r} {ry}" fill="none" '
        f'stroke="url(#g)" stroke-width="3" stroke-linecap="round" stroke-dasharray="{d}"/>'
        for r, ly, ry, d in rings)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{t["accent"]}"/><stop offset="1" stop-color="{t["accent2"]}"/>'
            f'</linearGradient></defs>'
            f'<rect x="1.5" y="1.5" width="61" height="61" rx="16" fill="{t["card"]}" stroke="#2E2A38" stroke-width="1.5"/>'
            f'<g transform="rotate(-14 32 36)">{paths}</g></svg>')


def app_icon(theme: str = DEFAULT_THEME) -> QIcon:
    renderer = QSvgRenderer(QByteArray(logo_svg(theme).encode()))
    ic = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        pm = QPixmap(s, s)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        renderer.render(p, QRectF(0, 0, s, s))
        p.end()
        ic.addPixmap(pm)
    return ic


def logo_pixmap(size: int, dpr: float = 2.0) -> QPixmap:
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(logo_svg().encode())).render(p, QRectF(0, 0, px, px))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def write_aux_icons(folder, theme: str = DEFAULT_THEME) -> dict[str, str]:
    """Combo arrow and checkbox tick as files, for use inside the style sheet."""
    from pathlib import Path

    t = THEMES[theme]
    out = {}
    for name, color in (("arrow", t["muted"]), ("check", t["accent_text"])):
        path = Path(folder) / f"{name}_{theme}.svg"
        path.write_text(icon_svg(name, color, 2.4), encoding="utf-8")
        out[name] = path.as_posix()
    return out


def full_stylesheet(theme: str, aux_folder) -> str:
    aux = write_aux_icons(aux_folder, theme)
    return stylesheet(theme).replace("__ARROW__", aux["arrow"]).replace("__CHECK__", aux["check"])
