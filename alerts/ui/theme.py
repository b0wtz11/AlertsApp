"""Colours, sizes and the Qt stylesheet for the popup. Tweak the look here."""

from PySide6.QtGui import QColor

CARD_WIDTH = 400
CARD_RADIUS = 20
CARD_PADDING = 24
SHADOW_MARGIN = 28  # transparent space around the card that holds the drop shadow
SCREEN_MARGIN = 20  # gap between the card and the screen edge

BG_TOP = QColor("#222741")
BG_BOTTOM = QColor("#14172A")
BORDER = QColor(255, 255, 255, 22)
ACCENT_A = QColor("#7C5CFF")  # violet
ACCENT_B = QColor("#19C3FF")  # cyan
BELL_LIGHT = QColor("#FFD66B")
BELL_DARK = QColor("#FF9F43")

TEXT = "#F2F4FF"
TEXT_MUTED = "#9AA3C7"

STYLESHEET = f"""
QLabel {{
    background: transparent;
    color: {TEXT};
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
}}
QLabel#title {{
    font-size: 20px;
    font-weight: 700;
}}
QLabel#date {{
    color: {TEXT_MUTED};
    font-size: 13px;
}}
QLabel#message {{
    color: #C9CFEA;
    font-size: 14px;
}}
QPushButton {{
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
    font-size: 14px;
    font-weight: 600;
    border: none;
    border-radius: 11px;
    padding: 10px 18px;
}}
QPushButton#primary {{
    color: white;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {ACCENT_A.name()}, stop:1 {ACCENT_B.name()});
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #8E73FF, stop:1 #4AD0FF);
}}
QPushButton#primary:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #6847F0, stop:1 #0FAEE6);
}}
QPushButton#primary:disabled {{
    color: white;
    background: #2FBF8A;
}}
QPushButton#secondary {{
    color: {TEXT};
    background: rgba(255, 255, 255, 20);
}}
QPushButton#secondary:hover {{
    background: rgba(255, 255, 255, 36);
}}
QPushButton#secondary:pressed {{
    background: rgba(255, 255, 255, 12);
}}
QPushButton#secondary:disabled {{
    color: rgba(242, 244, 255, 90);
    background: rgba(255, 255, 255, 10);
}}
QPushButton#secondary::menu-indicator {{
    image: none;
    width: 0px;
}}
QPushButton#ghost {{
    color: {TEXT_MUTED};
    background: transparent;
    padding: 10px 8px;
}}
QPushButton#ghost:hover {{
    color: {TEXT};
}}
QPushButton#ghost:disabled {{
    color: rgba(154, 163, 199, 90);
}}
QMenu {{
    background: #1B1F36;
    color: {TEXT};
    border: 1px solid rgba(255, 255, 255, 30);
    border-radius: 10px;
    padding: 6px;
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
    font-size: 14px;
}}
QMenu::item {{
    padding: 8px 22px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background: rgba(124, 92, 255, 90);
}}
"""
