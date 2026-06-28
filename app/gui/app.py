"""Main application window with sidebar navigation."""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import ToolTip

from app.gui.theme import *
from app.gui.dashboard import DashboardFrame
from app.gui.temperature_diary import TemperatureDiaryFrame
from app.gui.schedule_diary import ScheduleFrame
from app.gui.settings import SettingsFrame


class DnevniciApp:
    """Main application class — window, sidebar, frame switching."""

    def __init__(self):
        self.root = tb.Window(themename="litera")
        self.root.title("Dnevnici — НАССР Дневници")
        self.root.geometry("1320x850")
        self.root.minsize(1024, 700)
        self.root.configure(bg=BG)

        # ── Apply custom theme styles ──
        apply_root_style(self.root)

        # ── State ──
        self.current_frame = None
        self.frames = {}
        self.sidebar_buttons = {}

        # ── Build UI ──
        self._create_layout()

        # Show dashboard by default
        self.show_frame("dashboard")

    def _create_layout(self):
        """Create main layout: sidebar + content area."""
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        # ── Sidebar ──
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR_BG, width=220)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_propagate(False)
        self._create_sidebar()

        # ── Content area ──
        self.content = tk.Frame(self.root, bg=BG, padx=24, pady=20)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

    def _make_sidemenu_btn(self, parent, icon_char, label, glyph, command=None, disabled=False):
        """Helper: create a styled sidebar button with icon and tooltip."""
        btn = tk.Button(
            parent,
            text=f"  {glyph}  {label}",
            font=(FONT_FAMILY, FONT_SM),
            fg=SIDEBAR_FG,
            bg=SIDEBAR_BG,
            activeforeground=SIDEBAR_ACTIVE_FG,
            activebackground=SIDEBAR_HOVER_BG,
            bd=0,
            relief="flat",
            padx=14,
            pady=9,
            anchor="w",
            cursor="hand2" if not disabled else "arrow",
            state="normal" if not disabled else "disabled",
            disabledforeground=TEXT_DISABLED,
            command=command,
        )
        btn.pack(fill="x", padx=6, pady=1)
        ToolTip(btn, text=icon_char)
        return btn

    def _create_sidebar(self):
        """Build the sidebar with navigation buttons."""

        # ── Brand header (no emoji) ──
        header = tk.Label(
            self.sidebar,
            text="Dnevnici",
            font=(FONT_FAMILY, FONT_XL, "bold"),
            fg=SIDEBAR_ACTIVE_FG,
            bg=SIDEBAR_BG,
            padx=18,
            pady=22,
            anchor="w",
        )
        header.pack(fill="x")
        ToolTip(header, text="НАССР дневник — система за контрол на хранителни продукти")

        # ── Separator ──
        sep = tk.Frame(self.sidebar, bg=SIDEBAR_HOVER_BG, height=1)
        sep.pack(fill="x", padx=12, pady=(0, 8))

        # ── Active navigation items ──
        items = [
            ("dashboard", "🏠", "Основно табло с преглед на всички модули"),
            ("temperature", "❄️", "Дневник за температури на хладилна техника"),
            ("schedule", "📅", "Месечен график за работа на служителите"),
        ]

        label_map = {
            "dashboard": "Табло",
            "temperature": "Температури",
            "schedule": "График",
        }
        for key, glyph, tip in items:
            btn = self._make_sidemenu_btn(
                self.sidebar, tip, label_map[key], glyph,
                command=lambda k=key: self.show_frame(k),
            )
            self.sidebar_buttons[key] = btn

        # ── Separator ──
        sep2 = tk.Frame(self.sidebar, bg=SIDEBAR_HOVER_BG, height=1)
        sep2.pack(fill="x", padx=12, pady=(8, 8))

        # Settings button
        settings_btn = self._make_sidemenu_btn(
            self.sidebar,
            "Управление на съоръжения, служители и зони за почистване",
            "Настройки", "⚙️",
            command=lambda: self.show_frame("settings"),
        )
        self.sidebar_buttons["settings"] = settings_btn

        # ── Locked section header ──
        tk.Label(
            self.sidebar,
            text="— предстои —",
            font=(FONT_FAMILY, FONT_XS, "italic"),
            fg=SIDEBAR_FG,
            bg=SIDEBAR_BG,
        ).pack(fill="x", padx=18, pady=(14, 4))

        # Locked items
        locked = [
            ("🧼", "Хигиена", "Дневник за почистване и дезинфекция"),
            ("📚", "Обучение", "Дневник за обучение на персонала"),
            ("🍽️", "Проследяемост", "Проследяемост на продукцията"),
            ("👤", "Лична хигиена", "Дневник за лична хигиена на персонала"),
            ("🛢️", "Мазнина", "Контрол на мазнини и фритюрници"),
        ]

        for glyph, label, tip in locked:
            self._make_sidemenu_btn(self.sidebar, tip, label, glyph, disabled=True)

        # ── Spacer ──
        spacer = tk.Frame(self.sidebar, bg=SIDEBAR_BG)
        spacer.pack(fill="y", expand=True)

    def show_frame(self, name):
        """Switch the content area to the named frame."""
        if self.current_frame is not None:
            self.current_frame.destroy()

        if name == "dashboard":
            self.current_frame = DashboardFrame(self.content, self)
        elif name == "temperature":
            self.current_frame = TemperatureDiaryFrame(self.content, self)
        elif name == "schedule":
            self.current_frame = ScheduleFrame(self.content, self)
        elif name == "settings":
            self.current_frame = SettingsFrame(self.content, self)
        else:
            self.current_frame = DashboardFrame(self.content, self)

        self.current_frame.pack(fill="both", expand=True)

        # Update sidebar button styles
        for key, btn in self.sidebar_buttons.items():
            if key == name:
                btn.configure(bg=SIDEBAR_ACTIVE_BG, fg=SIDEBAR_ACTIVE_FG)
            else:
                btn.configure(bg=SIDEBAR_BG, fg=SIDEBAR_FG)

    def run(self):
        """Start the application."""
        self.root.mainloop()
