"""Schedule — monthly work schedule for employees."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import calendar as cal_mod

import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import ToolTip

from app import database as db
from app.gui.theme import *
FONT = FONT_FAMILY

MONTH_NAMES = [
    "Януари", "Февруари", "Март", "Април", "Май", "Юни",
    "Юли", "Август", "Септември", "Октомври", "Ноември", "Декември",
]
WEEKDAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
WEEKDAY_FULL = [
    "Понеделник", "Вторник", "Сряда", "Четвъртък",
    "Петък", "Събота", "Неделя",
]


class ScheduleFrame(tb.Frame):
    """Monthly work schedule with employee x day grid."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        now = datetime.now()
        self.view_year = now.year
        self.view_month = now.month
        self.employees = []
        self.schedule = {}  # {(emp_id, day): shift_type}
        self.cell_labels = {}  # {(emp_id, day): label_widget}
        self.shift_colors = {
            "1": ACCENT,
            "2": PRIMARY,
            "Р": "#E65100",  # deep orange for regular/full-day
            "П": TEXT_DISABLED,
            "": TEXT_DISABLED,
        }
        self.shift_bg = {
            "1": ACCENT_LIGHT,
            "2": "#E3F2FD",  # light blue
            "Р": "#FFF3E0",  # light orange
            "П": SURFACE_ALT,
            "": SURFACE_ALT,
        }
        self._create_header()
        self._create_month_nav()
        self._create_summary_bar()
        self._create_grid_container()
        self._load_month()

    # ── Header ──

    def _create_header(self):
        frame = tb.Frame(self)
        frame.pack(fill="x", pady=(0, 8))

        tb.Label(
            frame,
            text="📅 График за работа",
            font=(FONT, 22, "bold"),
            bootstyle="success",
        ).pack(side="left")
        ToolTip(frame.winfo_children()[-1],
                text="Месечен график на служителите — смени и почивки")

        right = tb.Frame(frame)
        right.pack(side="right")

        gen_btn = tb.Button(
            right, text="🔄 Генерирай", bootstyle="info",
            padding=(14, 8),
            command=self._regenerate,
        )
        gen_btn.pack(side="left", padx=2)
        ToolTip(gen_btn, text="Генерирай график за този месец по зададените правила")

        gear_btn = tb.Button(
            right, text="⚙️", bootstyle="secondary",
            width=4, padding=(6, 4),
            command=lambda: self.app.show_frame("settings"),
        )
        gear_btn.pack(side="left", padx=2)
        ToolTip(gear_btn, text="Настройки — управление на служители и смени")

    # ── Month navigation ──

    def _create_month_nav(self):
        nav = tb.Frame(self)
        nav.pack(fill="x", pady=(0, 10))

        tb.Button(nav, text="◀◀", bootstyle="secondary",
                  width=3, command=self._prev_year).pack(side="left", padx=(0, 2))
        ToolTip(nav.winfo_children()[-1], text="Предходна година")

        tb.Button(nav, text="◀", bootstyle="secondary",
                  width=3, command=self._prev_month).pack(side="left", padx=(0, 6))
        ToolTip(nav.winfo_children()[-1], text="Предходен месец")

        self.month_lbl = tb.Label(
            nav,
            text="",
            font=(FONT, 16, "bold"),
            bootstyle="primary",
            padding=(15, 5),
        )
        self.month_lbl.pack(side="left", padx=2)

        tb.Button(nav, text="▶", bootstyle="secondary",
                  width=3, command=self._next_month).pack(side="left", padx=6)
        ToolTip(nav.winfo_children()[-1], text="Следващ месец")

        tb.Button(nav, text="▶▶", bootstyle="secondary",
                  width=3, command=self._next_year).pack(side="left", padx=(0, 15))
        ToolTip(nav.winfo_children()[-1], text="Следваща година")

        tb.Button(nav, text="📅 Този месец", bootstyle="info",
                  width=12, command=self._go_today).pack(side="left")
        ToolTip(nav.winfo_children()[-1], text="Връщане към текущия месец")

        # Info badge
        self.info_lbl = tb.Label(
            nav, text="", font=(FONT, 10), bootstyle="secondary",
            padding=(10, 4),
        )
        self.info_lbl.pack(side="right")

    # ── Summary bar ──

    def _create_summary_bar(self):
        self.summary = tb.Frame(self)
        self.summary.pack(fill="x", pady=(0, 8))

        # Header row: empty corner + day headers stacked
        self.header_frame = tb.Frame(self.summary)
        self.header_frame.pack(fill="x")

        # Empty corner for employee name column
        tb.Label(self.header_frame, text="", width=18).pack(side="left")

        # Day header columns (weekday + date number)
        self.day_headers = tb.Frame(self.header_frame)
        self.day_headers.pack(side="left")

        # Legend
        leg = tb.Frame(self.summary)
        leg.pack(fill="x", pady=(2, 0))
        for txt, color, tip in [
            ("1", ACCENT, "Смяна 1 — 8:00-12:00 (пон-пет, 4ч)"),
            ("2", PRIMARY, "Смяна 2 — 15:00-19:00 (пон-пет, 4ч)"),
            ("Р", "#E65100", "Редовна смяна — 8:00-16:00 (пон-пет, 8ч)"),
            ("П", TEXT_DISABLED, "Почивен ден"),
        ]:
            lbl = tb.Label(
                leg, text=f"  {txt}  ", font=(FONT, 8, "bold"),
                foreground=color, background=SURFACE_ALT,
                padding=(4, 1),
            )
            lbl.pack(side="left", padx=(0, 8))
            ToolTip(lbl, text=tip)

    # ── Scrollable grid ──

    def _create_grid_container(self):
        container = tb.Frame(self)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0, bg=BG)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.grid_frame = tb.Frame(canvas)

        self.grid_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._canvas = canvas

    # ── Navigation helpers ──

    def _prev_month(self):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._load_month()

    def _next_month(self):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._load_month()

    def _prev_year(self):
        self.view_year -= 1
        self._load_month()

    def _next_year(self):
        self.view_year += 1
        self._load_month()

    def _go_today(self):
        now = datetime.now()
        self.view_year = now.year
        self.view_month = now.month
        self._load_month()

    # ── Load / render ──

    def _load_month(self):
        self.month_lbl.configure(
            text=f"{MONTH_NAMES[self.view_month - 1]} {self.view_year}"
        )

        # Load or generate
        rows = db.get_or_generate_schedule(self.view_year, self.view_month)

        # Build lookup: {(emp_id, day): shift_type}
        self.schedule = {}
        self.employees = []
        seen = set()
        for r in rows:
            self.schedule[(r["employee_id"], r["day"])] = r["shift_type"]
            if r["employee_id"] not in seen:
                self.employees.append(r)
                seen.add(r["employee_id"])

        # Info badge
        _, days_in_month = cal_mod.monthrange(self.view_year, self.view_month)
        self.info_lbl.configure(
            text=f"{len(self.employees)} служителя × {days_in_month} дни"
        )

        self._render_grid()

    def _render_grid(self):
        # Clear existing grid
        for w in self.grid_frame.winfo_children():
            w.destroy()

        _, days_in_month = cal_mod.monthrange(self.view_year, self.view_month)
        first_weekday = cal_mod.monthrange(self.view_year, self.view_month)[0]

        # Rebuild day headers
        for w in self.day_headers.winfo_children():
            w.destroy()

        # Day of week labels row
        wd_row = tb.Frame(self.day_headers)
        wd_row.pack(fill="x")
        for day in range(1, days_in_month + 1):
            wd = (first_weekday + day - 1) % 7
            is_weekend = wd >= 5
            fg = TEXT_DISABLED if is_weekend else TEXT
            tb.Label(
                wd_row,
                text=WEEKDAY_NAMES[wd],
                font=(FONT, 8, "bold"),
                foreground=fg,
                width=3, anchor="center",
            ).pack(side="left", padx=1)

        # Day number row
        daynum_row = tb.Frame(self.day_headers)
        daynum_row.pack(fill="x")

        for day in range(1, days_in_month + 1):
            wd = (first_weekday + day - 1) % 7
            is_weekend = wd >= 5
            fg = TEXT_DISABLED if is_weekend else TEXT
            tb.Label(
                daynum_row,
                text=str(day),
                font=(FONT, 9, "bold"),
                foreground=fg,
                width=3, anchor="center",
            ).pack(side="left", padx=1)

        # Employee rows
        self.cell_labels = {}
        for emp in self.employees:
            emp_id = emp["employee_id"]
            name = f"{emp['first_name']} {emp['last_name']}"
            work_type = emp["work_type"]
            shift = emp["default_shift"]

            row = tb.Frame(self.grid_frame, padding=(0, 1))
            row.pack(fill="x", pady=1)

            # Employee label
            hours_label = "8ч" if shift == "Р" else "4ч"
            if shift == "Р":
                shift_hours_display = "ред."
            elif shift == "1":
                shift_hours_display = "08-12"
            elif shift == "2":
                shift_hours_display = "15-19"
            else:
                shift_hours_display = ""
            emp_lbl = tk.Label(
                row,
                text=f"  {name}  ",
                font=(FONT, 10, "bold"),
                bg=SURFACE,
                fg=TEXT,
                anchor="w",
                width=18,
                padx=6,
                pady=4,
            )
            emp_lbl.pack(side="left")

            # Shift badge
            tb.Label(
                row, text=shift_hours_display,
                font=(FONT, 8),
                bootstyle="secondary",
                padding=(4, 0),
            ).pack(side="left", padx=(0, 4))

            # Day cells
            for day in range(1, days_in_month + 1):
                shift_type = self.schedule.get((emp_id, day), "П")
                bg_color = self.shift_bg.get(shift_type, SURFACE_ALT)
                fg_color = self.shift_colors.get(shift_type, TEXT_DISABLED)

                cell = tk.Label(
                    row,
                    text=shift_type if shift_type else " ",
                    font=(FONT, 10, "bold"),
                    bg=bg_color,
                    fg=fg_color,
                    width=3,
                    height=1,
                    padx=1,
                    pady=3,
                    cursor="hand2",
                )
                cell.pack(side="left", padx=1)
                self.cell_labels[(emp_id, day)] = cell

                # Click to toggle
                cell.bind(
                    "<Button-1>",
                    lambda e, eid=emp_id, d=day: self._toggle_cell(eid, d),
                )

                # Tooltip
                wd = (first_weekday + day - 1) % 7
                ToolTip(
                    cell,
                    text=f"{name} — {day} {MONTH_NAMES[self.view_month - 1]} "
                         f"({WEEKDAY_FULL[wd]}): {'Работа' if shift_type in ('1','2','Р') else 'Почивка'}"
                         f"{' см.' + shift_type if shift_type in ('1','2') else (' ред.' if shift_type == 'Р' else '')}",
                )

            # Summary per employee
            work_days = sum(
                1 for d in range(1, days_in_month + 1)
                if self.schedule.get((emp_id, d), "П") in ("1", "2", "Р")
            )
            total_hours = sum(
                8 if self.schedule.get((emp_id, d), "П") == "Р" else 4
                for d in range(1, days_in_month + 1)
                if self.schedule.get((emp_id, d), "П") in ("1", "2", "Р")
            )
            summary_lbl = tk.Label(
                row,
                text=f"{work_days}д/{total_hours}ч",
                font=(FONT, 9, "bold"),
                bg=SURFACE,
                fg=ACCENT,
                width=8,
                anchor="w",
                padx=4,
            )
            summary_lbl.pack(side="left", padx=(4, 0))
            ToolTip(summary_lbl, text=f"Работни дни: {work_days}, общо {total_hours}ч")

    # ── Cell toggle ──

    def _toggle_cell(self, emp_id, day):
        """Click to cycle: 1 → 2 → Р → П → 1."""
        current = self.schedule.get((emp_id, day), "П")
        cycle = {"1": "2", "2": "Р", "Р": "П", "П": "1"}
        new = cycle.get(current, "1")

        db.update_schedule_cell(emp_id, self.view_year, self.view_month, day, new)
        self._load_month()  # Reload to reflect changes

    # ── Regenerate ──

    def _regenerate(self):
        """Re-generate schedule for this month."""
        if messagebox.askyesno(
            "Потвърждение",
            f"Генериране на график за {MONTH_NAMES[self.view_month - 1]} {self.view_year}?\n"
            "Ръчните корекции ще бъдат загубени.",
        ):
            db.generate_month_schedule(self.view_year, self.view_month)
            self._load_month()
            messagebox.showinfo(
                "Готово",
                f"Графикът за {MONTH_NAMES[self.view_month - 1]} {self.view_year} е генериран.",
            )
