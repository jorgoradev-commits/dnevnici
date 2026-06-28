"""Dashboard — main navigation hub with clean unified cards."""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import ToolTip

from app.gui.theme import *

# ── Card data — all use the same white surface, accent varies ──
CARD_DATA = [
    {
        "key": "temperature",
        "icon": "❄️",
        "title": "Температури",
        "desc": "Дневник за температури на хладилна техника",
        "tip": "Запис на сутрешни и вечерни измервания на хладилници, фризери и топла витрина",
        "accent": ACCENT,
        "locked": False,
    },
    {
        "key": "hygiene",
        "icon": "🧼",
        "title": "Хигиена",
        "desc": "Почистване и дезинфекция",
        "tip": "Дневник за ежедневно и седмично почистване на всички зони",
        "accent": PRIMARY,
        "locked": True,
    },
    {
        "key": "schedule",
        "icon": "📅",
        "title": "График",
        "desc": "Месечен график за работа",
        "tip": "Автоматично генериране и редактиране на месечен работен график за служителите",
        "accent": ACCENT,
        "locked": False,
    },
    {
        "key": "training",
        "icon": "📚",
        "title": "Обучение",
        "desc": "Обучение на персонала",
        "tip": "Дневник за проведени обучения и инструктажи по безопасност на храните",
        "accent": PRIMARY,
        "locked": True,
    },
    {
        "key": "traceability",
        "icon": "🍽️",
        "title": "Проследяемост",
        "desc": "Проследяемост на продукти",
        "tip": "Регистър за партиди, доставчици и срокове на годност",
        "accent": ACCENT,
        "locked": True,
    },
    {
        "key": "personal_hygiene",
        "icon": "👤",
        "title": "Лична хигиена",
        "desc": "Здраве на персонала",
        "tip": "Дневник за медицински прегледи и лична хигиена",
        "accent": PRIMARY,
        "locked": True,
    },
    {
        "key": "oil_check",
        "icon": "🛢️",
        "title": "Мазнина",
        "desc": "Контрол на мазнини",
        "tip": "Дневник за смяна на мазнини във фритюрници",
        "accent": ACCENT,
        "locked": True,
    },
    {
        "key": "ddd",
        "icon": "🧪",
        "title": "ДДД Мероприятия",
        "desc": "Дезинфекция, дератизация, дезинсекция",
        "tip": "Дневник за проведени ДДД мероприятия — дата, вид, препарат, изпълнител",
        "accent": PRIMARY,
        "locked": True,
    },
]


class DashboardFrame(tb.Frame):
    """Dashboard with clean card-buttons for all modules."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._create_widgets()

    def _create_widgets(self):
        # Top greeting — no emoji in header
        tb.Label(
            self,
            text="Добре дошли в Dnevnici",
            font=(FONT_FAMILY, FONT_XXL, "bold"),
            bootstyle="primary",
        ).pack(anchor="w", pady=(0, 2))

        tb.Label(
            self,
            text="НАССР система за контрол на хранителни продукти",
            font=(FONT_FAMILY, FONT_SM),
            bootstyle="secondary",
        ).pack(anchor="w", pady=(0, 24))

        # Cards grid
        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="both", expand=True)

        for i, info in enumerate(CARD_DATA):
            row = i // 3
            col = i % 3
            grid.grid_columnconfigure(col, weight=1)
            grid.grid_rowconfigure(row, weight=1)

            self._create_card(grid, row, col, info)

    def _create_card(self, parent, row, col, info):
        """Create one card — white surface, left accent border, hover effect."""
        card = tk.Frame(
            parent,
            bg=SURFACE,
            highlightbackground=BORDER_LIGHT,
            highlightthickness=1,
            cursor="hand2" if not info["locked"] else "",
        )
        card.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        card.grid_propagate(False)

        # Left accent stripe
        stripe = tk.Frame(card, bg=info["accent"], width=4)
        stripe.pack(fill="y", side="left")
        stripe.pack_propagate(False)

        # Inner content
        inner = tk.Frame(card, bg=SURFACE, padx=18, pady=18)
        inner.pack(fill="both", expand=True)

        # Icon
        icon_lbl = tk.Label(
            inner,
            text=info["icon"],
            font=(FONT_FAMILY, 32),
            bg=SURFACE,
            fg=info["accent"],
        )
        icon_lbl.pack(anchor="w", pady=(0, 8))

        # Title
        title_lbl = tk.Label(
            inner,
            text=info["title"],
            font=(FONT_FAMILY, FONT_LG, "bold"),
            bg=SURFACE,
            fg=TEXT,
            anchor="w",
        )
        title_lbl.pack(anchor="w", fill="x")

        # Description
        desc_lbl = tk.Label(
            inner,
            text=info["desc"],
            font=(FONT_FAMILY, FONT_XS),
            bg=SURFACE,
            fg=TEXT_SECONDARY,
            anchor="w",
            wraplength=280,
            justify="left",
        )
        desc_lbl.pack(anchor="w", pady=(4, 0))

        # Spacer + lock badge
        spacer = tk.Frame(inner, bg=SURFACE, height=12)
        spacer.pack(fill="x")

        if info["locked"]:
            badge = tk.Label(
                inner,
                text="🔒 Предстои",
                font=(FONT_FAMILY, FONT_XS, "italic"),
                bg=SURFACE,
                fg=TEXT_DISABLED,
                anchor="se",
            )
            badge.pack(anchor="se")

        # Tooltip
        ToolTip(card, text=info["tip"])

        # Hover effect
        def on_enter(e, c=card):
            if not info["locked"]:
                c.configure(highlightbackground=info["accent"])

        def on_leave(e, c=card):
            c.configure(highlightbackground=BORDER_LIGHT)

        # Click handler
        if not info["locked"]:
            for w in (card, inner, icon_lbl, title_lbl, desc_lbl, stripe):
                w.bind("<Button-1>", lambda e: self._open_card(info["key"]))
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)
        else:
            card.config(cursor="")

    def _open_card(self, key):
        if key == "temperature":
            self.app.show_frame("temperature")
        elif key == "schedule":
            self.app.show_frame("schedule")
