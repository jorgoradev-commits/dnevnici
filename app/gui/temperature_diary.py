"""Temperature Monitoring Diary — manual entry, auto-fill, PDF export."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta, date
import calendar as cal_mod

import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import ToolTip

from app import database as db
from app.services import temperature_service as ts
from app.services import pdf_generator
from app.config import DATA_DIR, MORNING_TIME, EVENING_TIME
from app.gui.theme import *
FONT = FONT_FAMILY
import os


# ═══════════════════════════════════════════════════════════════
# Calendar popup — click on date to open
# ═══════════════════════════════════════════════════════════════

class CalendarDialog(tb.Toplevel):
    """Popup calendar to pick a date."""

    def __init__(self, parent, current_date=None):
        super().__init__(parent)
        self.result = None
        self.title("Избери дата")
        self.geometry("360x320")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        now = datetime.now()
        self.year = current_date.year if current_date else now.year
        self.month = current_date.month if current_date else now.month
        self.today = now.date()

        frame = tb.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        # Month navigation
        nav = tb.Frame(frame)
        nav.pack(fill="x", pady=(0, 8))

        tb.Button(nav, text="◀", bootstyle="secondary", width=3,
                  command=self._prev_month).pack(side="left")
        self.month_lbl = tb.Label(nav, text="", font=(FONT, 14, "bold"),
                                  bootstyle="primary", anchor="center")
        self.month_lbl.pack(side="left", fill="x", expand=True, padx=5)
        tb.Button(nav, text="▶", bootstyle="secondary", width=3,
                  command=self._next_month).pack(side="left")

        # Day grid
        self.grid_frame = tb.Frame(frame)
        self.grid_frame.pack(fill="both", expand=True)
        self._build_grid()

        # Buttons
        btn_row = tb.Frame(frame)
        btn_row.pack(fill="x", pady=(8, 0))
        tb.Button(btn_row, text="Днес", bootstyle="info", width=10,
                  command=self._go_today).pack(side="left")
        tb.Button(btn_row, text="✕ Затвори", bootstyle="secondary", width=10,
                  command=self.destroy).pack(side="right")

        self.wait_window()

    def _prev_month(self):
        if self.month == 1:
            self.month = 12
            self.year -= 1
        else:
            self.month -= 1
        self._rebuild()

    def _next_month(self):
        if self.month == 12:
            self.month = 1
            self.year += 1
        else:
            self.month += 1
        self._rebuild()

    def _go_today(self):
        d = datetime.now()
        self.result = d
        self.destroy()

    def _rebuild(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self._build_grid()

    def _build_grid(self):
        month_names = ["Януари", "Февруари", "Март", "Април", "Май", "Юни",
                       "Юли", "Август", "Септември", "Октомври", "Ноември", "Декември"]
        self.month_lbl.configure(text=f"{month_names[self.month-1]} {self.year}")

        # Weekday headers
        days_header = tb.Frame(self.grid_frame)
        days_header.pack(fill="x")
        for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]:
            tb.Label(days_header, text=d, font=(FONT, 9, "bold"),
                     bootstyle="secondary", width=4, anchor="center").pack(side="left", padx=1)

        # Day grid
        first_weekday, days_in_month = cal_mod.monthrange(self.year, self.month)
        # Monday=0 in monthrange, so shift: Monday=0 → first_weekday
        start_col = first_weekday  # 0=Monday

        wk_frame = tb.Frame(self.grid_frame)
        wk_frame.pack(fill="x")

        # Empty cells before first day
        for _ in range(start_col):
            tb.Label(wk_frame, text="", width=4).pack(side="left", padx=1)

        for day in range(1, days_in_month + 1):
            col = (start_col + day - 1) % 7
            if col == 0 and day > 1:
                wk_frame = tb.Frame(self.grid_frame)
                wk_frame.pack(fill="x")

            d = date(self.year, self.month, day)
            is_today = d == self.today
            style = "primary" if is_today else "secondary"

            btn = tb.Button(
                wk_frame, text=str(day), bootstyle=style,
                width=4, padding=(2, 2),
                command=lambda d=d: self._pick_date(d),
            )
            btn.pack(side="left", padx=1, pady=1)

    def _pick_date(self, d):
        self.result = datetime(d.year, d.month, d.day)
        self.destroy()


# ═══════════════════════════════════════════════════════════════
# Export date range dialog
# ═══════════════════════════════════════════════════════════════

class ExportRangeDialog(tb.Toplevel):
    """Dialog to pick from/to date for PDF export."""

    def __init__(self, parent):
        super().__init__(parent)
        self.result = None
        self.title("Експорт — избор на период")
        self.geometry("380x240")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        now = datetime.now()
        self.from_date = datetime(now.year, now.month, 1)  # start of month
        self.to_date = now

        frame = tb.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        tb.Label(frame, text="Експорт на HACCP дневник", font=(FONT, 14, "bold"),
                 bootstyle="primary").pack(anchor="w", pady=(0, 15))

        # From
        from_row = tb.Frame(frame)
        from_row.pack(fill="x", pady=4)
        tb.Label(from_row, text="От дата:", font=(FONT, 11), width=10).pack(side="left")
        self.from_lbl = tb.Label(from_row, text=self.from_date.strftime("%d.%m.%Y"),
                                 font=(FONT, 12, "bold"), bootstyle="info",
                                 padding=(10, 4))
        self.from_lbl.pack(side="left", padx=5)
        ToolTip(self.from_lbl, text="Натисни за избор на начална дата")
        self.from_lbl.bind("<Button-1>", lambda e: self._pick_from())

        tb.Button(from_row, text="📅", bootstyle="secondary", width=3,
                  command=self._pick_from).pack(side="left", padx=2)

        # To
        to_row = tb.Frame(frame)
        to_row.pack(fill="x", pady=4)
        tb.Label(to_row, text="До дата:", font=(FONT, 11), width=10).pack(side="left")
        self.to_lbl = tb.Label(to_row, text=self.to_date.strftime("%d.%m.%Y"),
                               font=(FONT, 12, "bold"), bootstyle="info",
                               padding=(10, 4))
        self.to_lbl.pack(side="left", padx=5)
        ToolTip(self.to_lbl, text="Натисни за избор на крайна дата")
        self.to_lbl.bind("<Button-1>", lambda e: self._pick_to())

        tb.Button(to_row, text="📅", bootstyle="secondary", width=3,
                  command=self._pick_to).pack(side="left", padx=2)

        btn_row = tb.Frame(frame)
        btn_row.pack(fill="x", pady=(15, 0))
        tb.Button(btn_row, text="🖨️ Експорт", bootstyle="success",
                  padding=(16, 10), command=self._export).pack(side="right", padx=3)
        tb.Button(btn_row, text="✕ Отказ", bootstyle="secondary",
                  padding=(16, 10), command=self.destroy).pack(side="right", padx=3)

        self.wait_window()

    def _pick_from(self):
        dlg = CalendarDialog(self, current_date=self.from_date)
        if dlg.result:
            self.from_date = dlg.result
            self.from_lbl.configure(text=self.from_date.strftime("%d.%m.%Y"))

    def _pick_to(self):
        dlg = CalendarDialog(self, current_date=self.to_date)
        if dlg.result:
            self.to_date = dlg.result
            self.to_lbl.configure(text=self.to_date.strftime("%d.%m.%Y"))

    def _export(self):
        if self.from_date > self.to_date:
            messagebox.showerror("Грешка", "Началната дата е след крайната!", parent=self)
            return
        self.result = (self.from_date, self.to_date)
        self.destroy()


# ═══════════════════════════════════════════════════════════════
# Main temperature diary frame
# ═══════════════════════════════════════════════════════════════

class TemperatureDiaryFrame(tb.Frame):
    """Temperature monitoring diary with date navigation, entry grid, auto-fill, PDF."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        today = datetime.now()
        self.view_date = today
        self.records = {}
        self.entry_widgets = {}
        self.equipment = []
        self._create_header()
        self._create_date_nav()
        self._create_legend()
        self._create_grid()
        self._create_actions()
        self._load_day()

    # ── Helpers ──

    def _fmt(self, d):
        return d.strftime("%Y-%m-%d")

    def _date_key(self, d):
        return d.strftime("%d.%m.%Y")

    # ── Header (title left, export + settings right) ──

    def _create_header(self):
        frame = tb.Frame(self)
        frame.pack(fill="x", pady=(0, 8))

        # Left: title
        tb.Label(
            frame,
            text="❄️ Температурен дневник",
            font=(FONT, 22, "bold"),
            bootstyle="success",
        ).pack(side="left")
        ToolTip(frame.winfo_children()[-1],
                text="Дневник за измерване на температурите на хладилна техника")

        # Right: small icon buttons
        right = tb.Frame(frame)
        right.pack(side="right")

        # Export button (printer icon)
        export_btn = tb.Button(
            right, text="🖨️", bootstyle="warning",
            width=4, padding=(6, 4),
            command=self._export_pdf,
        )
        export_btn.pack(side="left", padx=2)
        ToolTip(export_btn, text="Експорт — HACCP дневник за период (от-до дата)")

        # Settings gear
        gear_btn = tb.Button(
            right, text="⚙️", bootstyle="secondary",
            width=4, padding=(6, 4),
            command=lambda: self.app.show_frame("settings"),
        )
        gear_btn.pack(side="left", padx=2)
        ToolTip(gear_btn, text="Настройки — управление на съоръжения и служители")

    # ── Date navigation with month skip and calendar ──

    def _create_date_nav(self):
        nav = tb.Frame(self)
        nav.pack(fill="x", pady=(0, 10))

        # Month back
        tb.Button(nav, text="◀◀", bootstyle="secondary",
                  width=3, command=self._prev_month).pack(side="left", padx=(0, 2))
        ToolTip(nav.winfo_children()[-1], text="Един месец назад")

        # Day back
        tb.Button(nav, text="◀", bootstyle="secondary",
                  width=3, command=self._prev_day).pack(side="left", padx=(0, 6))
        ToolTip(nav.winfo_children()[-1], text="Предишен ден")

        # Date label (clickable for calendar)
        self.date_lbl = tb.Label(
            nav,
            text="",
            font=(FONT, 16, "bold"),
            bootstyle="primary",
            padding=(15, 5),
            cursor="hand2",
        )
        self.date_lbl.pack(side="left", padx=2)
        self.date_lbl.bind("<Button-1>", lambda e: self._open_calendar())
        ToolTip(self.date_lbl, text="Натисни за календар — избери произволна дата")

        # Day forward
        self.next_btn = tb.Button(nav, text="▶", bootstyle="secondary",
                                   width=3, command=self._next_day)
        self.next_btn.pack(side="left", padx=6)
        ToolTip(self.next_btn, text="Следващ ден")

        # Month forward
        tb.Button(nav, text="▶▶", bootstyle="secondary",
                  width=3, command=self._next_month).pack(side="left", padx=(0, 15))
        ToolTip(nav.winfo_children()[-1], text="Един месец напред")

        # Today button
        tb.Button(nav, text="📅 Днес", bootstyle="info",
                  width=8, command=self._go_today).pack(side="left")
        ToolTip(nav.winfo_children()[-1], text="Връщане към днешна дата")

    def _open_calendar(self):
        """Open calendar popup to pick a date."""
        dlg = CalendarDialog(self, current_date=self.view_date)
        if dlg.result:
            self.view_date = dlg.result
            self._load_day()

    def _prev_month(self):
        """Go back one month, staying on the same day if possible."""
        month = self.view_date.month - 1
        year = self.view_date.year
        if month == 0:
            month = 12
            year -= 1
        try:
            self.view_date = self.view_date.replace(year=year, month=month)
        except ValueError:
            # Day doesn't exist in target month (e.g., March 31 → Feb 28/29)
            _, last_day = cal_mod.monthrange(year, month)
            self.view_date = self.view_date.replace(year=year, month=month, day=last_day)
        self._load_day()

    def _next_month(self):
        """Go forward one month."""
        month = self.view_date.month + 1
        year = self.view_date.year
        if month == 13:
            month = 1
            year += 1
        try:
            self.view_date = self.view_date.replace(year=year, month=month)
        except ValueError:
            _, last_day = cal_mod.monthrange(year, month)
            self.view_date = self.view_date.replace(year=year, month=month, day=last_day)
        self._load_day()

    # ── Legend ──

    def _create_legend(self):
        leg = tb.Frame(self)
        leg.pack(fill="x", pady=(0, 8))

        items = [
            ("🌅", MORNING_TIME, "Сутрешно измерване (10:00 ч)"),
            ("🌙", EVENING_TIME, "Вечерно измерване (18:00 ч)"),
            ("🤖", "Авто", "Попълнено автоматично от системата"),
        ]

        for icon, label, tip in items:
            lbl = tb.Label(
                leg, text=f"{icon} {label}",
                font=(FONT, 9), bootstyle="secondary",
            )
            lbl.pack(side="left", padx=(0, 18))
            ToolTip(lbl, text=tip)

    # ── Equipment grid ──

    def _create_grid(self):
        """Scrollable grid with equipment rows."""
        canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.grid_frame = tb.Frame(canvas)

        self.grid_frame.bind("<Configure>",
                             lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self._canvas = canvas

        # Column headers
        headers = tb.Frame(self.grid_frame)
        headers.pack(fill="x", pady=(0, 6))

        tb.Label(headers, text="Съоръжение", font=(FONT, 12, "bold"),
                 bootstyle="primary", width=25, anchor="w").pack(side="left", padx=(5, 25))
        tb.Label(headers, text="🌅 10:00 ч", font=(FONT, 12, "bold"),
                 bootstyle="primary", width=14, anchor="center").pack(side="left")
        tb.Label(headers, text="🌙 18:00 ч", font=(FONT, 12, "bold"),
                 bootstyle="primary", width=14, anchor="center").pack(side="left")

    def _load_day(self):
        """Load data for the current view_date."""
        date_str = self._fmt(self.view_date)
        self.date_lbl.configure(text=self._date_key(self.view_date))

        # Disable next if in future
        tomorrow = datetime.now() + timedelta(days=1)
        self.next_btn.configure(state="disabled" if self.view_date >= tomorrow else "normal")

        # Fetch records
        self.records = db.get_temperature_records(date_str)
        self.equipment = db.get_equipment()

        # Rebuild rows
        for w in self.grid_frame.winfo_children()[1:]:
            w.destroy()
        self.entry_widgets = {}

        if not self.equipment:
            tb.Label(
                self.grid_frame,
                text="⚠️ Няма добавени съоръжения. Отидете в Настройки → Хладилна техника.",
                font=(FONT, 12),
                bootstyle="warning",
                padding=20,
            ).pack(fill="x", pady=20)
            return

        for eq in self.equipment:
            self._create_row(eq)

    def _create_row(self, eq):
        row = tb.Frame(self.grid_frame, padding=4)
        row.pack(fill="x", pady=2)

        type_map = {"fridge": "Хладилник", "freezer": "Фризер", "other": "Друго"}
        eq_type = type_map.get(eq["equipment_type"], eq["equipment_type"])
        eq_lbl = tb.Label(
            row, text=f"  {eq['name']}",
            font=(FONT, 12, "bold"),
            bootstyle="default",
            width=25,
            anchor="w",
        )
        eq_lbl.pack(side="left", padx=(10, 25))
        ToolTip(eq_lbl,
                text=f"{eq_type}\nИзискван диапазон: {eq['min_temp']}°C до {eq['max_temp']}°C")

        # Morning
        morning_key = (eq["id"], MORNING_TIME)
        morning_temp = ""
        morning_auto = False
        if morning_key in self.records:
            morning_temp = str(self.records[morning_key]["temperature"])
            morning_auto = self.records[morning_key].get("is_auto_generated", False)

        morning_entry = tb.Entry(row, font=(FONT, 13), width=12, justify="center")
        morning_entry.insert(0, morning_temp)
        morning_entry.pack(side="left", padx=5)
        ToolTip(morning_entry, text=f"Въведете температура за {eq['name']} — сутрин 10:00")

        if morning_auto:
            auto_lbl = tb.Label(row, text="🤖", font=(FONT, 10), bootstyle="secondary")
            auto_lbl.pack(side="left")
            ToolTip(auto_lbl, text="Попълнено автоматично")

        tb.Label(row, text="  │  ", font=(FONT, 10), bootstyle="secondary").pack(side="left")

        # Evening
        evening_key = (eq["id"], EVENING_TIME)
        evening_temp = ""
        evening_auto = False
        if evening_key in self.records:
            evening_temp = str(self.records[evening_key]["temperature"])
            evening_auto = self.records[evening_key].get("is_auto_generated", False)

        evening_entry = tb.Entry(row, font=(FONT, 13), width=12, justify="center")
        evening_entry.insert(0, evening_temp)
        evening_entry.pack(side="left", padx=5)
        ToolTip(evening_entry, text=f"Въведете температура за {eq['name']} — вечер 18:00")

        if evening_auto:
            auto_lbl = tb.Label(row, text="🤖", font=(FONT, 10), bootstyle="secondary")
            auto_lbl.pack(side="left")
            ToolTip(auto_lbl, text="Попълнено автоматично")

        self.entry_widgets[eq["id"]] = {
            MORNING_TIME: morning_entry,
            EVENING_TIME: evening_entry,
        }

    # ── Action buttons ──

    def _create_actions(self):
        act = tb.Frame(self)
        act.pack(fill="x", pady=(10, 0))

        tb.Button(
            act, text="💾 Запази", bootstyle="success",
            padding=(16, 10), command=self._save_day,
        ).pack(side="left", padx=3)
        ToolTip(act.winfo_children()[-1],
                text="Запазва въведените температури за текущата дата")

        tb.Button(
            act, text="🤖 Впиши", bootstyle="info",
            padding=(16, 10), command=self._auto_fill,
        ).pack(side="left", padx=3)
        ToolTip(act.winfo_children()[-1],
                text="Попълва автоматично липсващи дати от последния запис до вчера")

    # ── Save ──

    def _save_day(self):
        date_str = self._fmt(self.view_date)
        saved = 0
        errors = []

        for eq in self.equipment:
            eq_id = eq["id"]
            for time_key, entry in self.entry_widgets.get(eq_id, {}).items():
                val = entry.get().strip()
                if val:
                    try:
                        temp = float(val.replace(",", "."))
                        if temp < eq["min_temp"] or temp > eq["max_temp"]:
                            if not messagebox.askyesno(
                                "⚠️ Извън норма",
                                f"{eq['name']} ({time_key}): {temp}°C\n"
                                f"Норма: {eq['min_temp']}..{eq['max_temp']}°C\n"
                                f"Запазване въпреки това?",
                            ):
                                continue
                        db.save_temperature_record(eq_id, date_str, time_key, temp)
                        saved += 1
                    except ValueError:
                        errors.append(f"{eq['name']}: невалидна стойност")

        msg = f"✅ Запазени {saved} записа."
        if errors:
            msg += "\n❌ Грешки: " + "; ".join(errors)
        messagebox.showinfo("Запазване", msg)
        self._load_day()

    # ── Auto-fill ──

    def _auto_fill(self):
        count, msg = ts.run_auto_fill()
        messagebox.showinfo("Впиши", msg)
        if count > 0:
            # Отиди на последната попълнена дата за да видиш резултата
            yesterday = datetime.now() - timedelta(days=1)
            self.view_date = yesterday
        self._load_day()

    # ── PDF Export (with date range dialog) ──

    def _export_pdf(self):
        dlg = ExportRangeDialog(self)
        if dlg.result:
            from_dt, to_dt = dlg.result
            path = pdf_generator.generate_temperature_pdf(
                month=from_dt.month, year=from_dt.year,
                from_date=from_dt, to_date=to_dt,
            )
            if path and os.path.exists(path):
                reply = messagebox.askyesno(
                    "✅ Експорт",
                    f"PDF генериран:\n{path}\n\nДа се отвори ли файлът?",
                )
                if reply:
                    os.startfile(path)

    # ── Date navigation ──

    def _prev_day(self):
        self.view_date -= timedelta(days=1)
        self._load_day()

    def _next_day(self):
        self.view_date += timedelta(days=1)
        self._load_day()

    def _go_today(self):
        self.view_date = datetime.now()
        self._load_day()
