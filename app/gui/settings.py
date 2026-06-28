"""Settings frame — tabs for equipment, employees, and cleaning zones."""

import tkinter as tk
from tkinter import ttk, messagebox

import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import ToolTip

from app import database as db
from app.gui.theme import *
FONT = FONT_FAMILY


class SettingsFrame(tb.Frame):
    """Settings with Notebook tabs."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._create_widgets()

    def _create_widgets(self):
        tb.Label(
            self,
            text="⚙️ Настройки",
            font=(FONT, 22, "bold"),
            bootstyle="primary",
        ).pack(anchor="w", pady=(0, 12))

        self.window = self.winfo_toplevel()

        # Notebook with larger tabs
        style = tb.Style()
        style.configure("TNotebook.Tab", font=(FONT, 11))

        self.notebook = tb.Notebook(self, bootstyle="primary-tabs")
        self.notebook.pack(fill="both", expand=True)

        self.equipment_tab = tb.Frame(self.notebook, padding=12)
        self.notebook.add(self.equipment_tab, text="❄️ Хладилна техника")
        self._build_equipment_tab()

        self.employees_tab = tb.Frame(self.notebook, padding=12)
        self.notebook.add(self.employees_tab, text="👤 Служители")
        self._build_employees_tab()

        self.cleaning_tab = tb.Frame(self.notebook, padding=12)
        self.notebook.add(self.cleaning_tab, text="🧼 Зони за почистване")
        self._build_cleaning_tab()

    # ══════════════════════════════════════════════════
    # HELPERS
    # ══════════════════════════════════════════════════

    def _make_tree(self, parent, columns, col_widths, headings):
        """Create a styled Treeview with scrollbar."""
        frame = tb.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(0, 10))

        tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
            height=10,
        )

        for col, w, h in zip(columns, col_widths, headings):
            tree.heading(col, text=h)
            tree.column(col, width=w, anchor="center")

        # Increase row height via style
        style = tb.Style()
        style.configure("Treeview", font=(FONT, 11), rowheight=28)
        style.configure("Treeview.Heading", font=(FONT, 11, "bold"))

        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        return tree

    def _make_btn_bar(self, parent, buttons):
        """Create a button bar. buttons: [(text, bootstyle, tooltip, command), ...]"""
        bar = tb.Frame(parent)
        bar.pack(fill="x")
        for text, style, tip, cmd in buttons:
            btn = tb.Button(
                bar, text=text, bootstyle=style,
                padding=(14, 9), command=cmd,
            )
            btn.pack(side="left", padx=3)
            ToolTip(btn, text=tip)

    # ══════════════════════════════════════════════════
    # EQUIPMENT
    # ══════════════════════════════════════════════════

    def _build_equipment_tab(self):
        self.eq_tree = self._make_tree(
            self.equipment_tab,
            columns=("id", "name", "type", "min_temp", "max_temp", "active"),
            col_widths=[40, 220, 110, 100, 100, 90],
            headings=["ID", "Име", "Тип", "Мин. T°C", "Макс. T°C", "Активно"],
        )

        self._make_btn_bar(self.equipment_tab, [
            ("➕  Добави", "success", "Добавяне на ново хладилно съоръжение", self._add_equipment),
            ("✏️  Редактирай", "info", "Редактиране на избраното съоръжение", self._edit_equipment),
            ("🗑️  Изтрий", "danger", "Изтриване на избраното съоръжение", self._delete_equipment),
            ("🔄  Акт./Деакт.", "secondary", "Активиране или деактивиране на съоръжение", self._toggle_equipment_active),
        ])

        self._refresh_equipment()

    def _refresh_equipment(self):
        for row in self.eq_tree.get_children():
            self.eq_tree.delete(row)
        for eq in db.get_equipment(only_active=False):
            type_map = {"fridge": "Хладилник", "freezer": "Фризер", "other": "Друго"}
            active_text = "✅ Да" if eq["is_active"] else "❌ Не"
            self.eq_tree.insert("", "end", values=(
                eq["id"], eq["name"],
                type_map.get(eq["equipment_type"], eq["equipment_type"]),
                eq["min_temp"], eq["max_temp"], active_text,
            ))

    def _add_equipment(self):
        dialog = EquipmentDialog(self.window, title="Добави хладилно съоръжение")
        if dialog.result:
            db.add_equipment(
                dialog.result["name"], dialog.result["eq_type"],
                dialog.result["min_temp"], dialog.result["max_temp"],
            )
            self._refresh_equipment()

    def _edit_equipment(self):
        selected = self.eq_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете съоръжение от списъка.")
            return
        item = self.eq_tree.item(selected[0])
        eq_id = item["values"][0]
        equipment = db.get_equipment(only_active=False)
        eq = next((e for e in equipment if e["id"] == eq_id), None)
        if not eq:
            return
        dialog = EquipmentDialog(
            self.window, title="Редактирай съоръжение",
            name=eq["name"], eq_type=eq["equipment_type"],
            min_temp=eq["min_temp"], max_temp=eq["max_temp"],
        )
        if dialog.result:
            db.update_equipment(
                eq_id, dialog.result["name"], dialog.result["eq_type"],
                dialog.result["min_temp"], dialog.result["max_temp"],
            )
            self._refresh_equipment()

    def _delete_equipment(self):
        selected = self.eq_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете съоръжение от списъка.")
            return
        item = self.eq_tree.item(selected[0])
        eq_id, name = item["values"][0], item["values"][1]
        if messagebox.askyesno("Потвърждение", f"Изтриване на '{name}'?"):
            db.delete_equipment(eq_id)
            self._refresh_equipment()

    def _toggle_equipment_active(self):
        selected = self.eq_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете съоръжение от списъка.")
            return
        item = self.eq_tree.item(selected[0])
        eq_id = item["values"][0]
        equipment = db.get_equipment(only_active=False)
        eq = next((e for e in equipment if e["id"] == eq_id), None)
        if eq:
            db.toggle_equipment_active(eq_id, not eq["is_active"])
            self._refresh_equipment()

    # ══════════════════════════════════════════════════
    # EMPLOYEES
    # ══════════════════════════════════════════════════

    def _build_employees_tab(self):
        self.emp_tree = self._make_tree(
            self.employees_tab,
            columns=("id", "first_name", "last_name", "position", "work_type", "shift", "active"),
            col_widths=[40, 140, 140, 170, 140, 80, 90],
            headings=["ID", "Име", "Фамилия", "Длъжност", "Работно време", "Смяна", "Активен"],
        )

        self._make_btn_bar(self.employees_tab, [
            ("➕  Добави", "success", "Добавяне на нов служител", self._add_employee),
            ("✏️  Редактирай", "info", "Редактиране на избрания служител", self._edit_employee),
            ("🗑️  Изтрий", "danger", "Изтриване на избрания служител", self._delete_employee),
            ("🔄  Акт./Деакт.", "secondary", "Активиране или деактивиране на служител", self._toggle_employee_active),
        ])

        self._refresh_employees()

    def _refresh_employees(self):
        for row in self.emp_tree.get_children():
            self.emp_tree.delete(row)
        for emp in db.get_employees(only_active=False):
            wt = "Пълен ден (8ч)" if emp["work_type"] == "full" else "Половин ден (4ч)"
            shift = emp.get("default_shift", "1")
            shift_map = {"1": "8:00-12:00", "2": "15:00-19:00", "Р": "8:00-16:00"}
            shift_text = shift_map.get(shift, f"см. {shift}")
            active_text = "✅ Да" if emp["is_active"] else "❌ Не"
            self.emp_tree.insert("", "end", values=(
                emp["id"], emp["first_name"], emp["last_name"],
                emp["position"], wt, shift_text, active_text,
            ))

    def _add_employee(self):
        dialog = EmployeeDialog(self.window, title="Добави служител")
        if dialog.result:
            db.add_employee(
                dialog.result["first_name"], dialog.result["last_name"],
                dialog.result["position"], dialog.result["work_type"],
                dialog.result["default_shift"],
            )
            self._refresh_employees()

    def _edit_employee(self):
        selected = self.emp_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете служител от списъка.")
            return
        item = self.emp_tree.item(selected[0])
        emp_id = item["values"][0]
        employees = db.get_employees(only_active=False)
        emp = next((e for e in employees if e["id"] == emp_id), None)
        if not emp:
            return
        dialog = EmployeeDialog(
            self.window, title="Редактирай служител",
            first_name=emp["first_name"], last_name=emp["last_name"],
            position=emp["position"], work_type=emp["work_type"],
            default_shift=emp.get("default_shift", "1"),
        )
        if dialog.result:
            db.update_employee(
                emp_id, dialog.result["first_name"], dialog.result["last_name"],
                dialog.result["position"], dialog.result["work_type"],
                dialog.result["default_shift"],
            )
            self._refresh_employees()

    def _delete_employee(self):
        selected = self.emp_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете служител.")
            return
        item = self.emp_tree.item(selected[0])
        emp_id, name = item["values"][0], f"{item['values'][1]} {item['values'][2]}"
        if messagebox.askyesno("Потвърждение", f"Изтриване на '{name}'?"):
            db.delete_employee(emp_id)
            self._refresh_employees()

    def _toggle_employee_active(self):
        selected = self.emp_tree.selection()
        if not selected:
            return
        item = self.emp_tree.item(selected[0])
        emp_id = item["values"][0]
        employees = db.get_employees(only_active=False)
        emp = next((e for e in employees if e["id"] == emp_id), None)
        if emp:
            db.toggle_employee_active(emp_id, not emp["is_active"])
            self._refresh_employees()

    # ══════════════════════════════════════════════════
    # CLEANING ZONES
    # ══════════════════════════════════════════════════

    def _build_cleaning_tab(self):
        self.cln_tree = self._make_tree(
            self.cleaning_tab,
            columns=("id", "name", "frequency", "cleaning_time", "detergent", "active"),
            col_widths=[40, 220, 140, 90, 170, 90],
            headings=["ID", "Зона", "Честота", "Час", "Препарат", "Активна"],
        )

        self._make_btn_bar(self.cleaning_tab, [
            ("➕  Добави", "success", "Добавяне на нова зона за почистване", self._add_cleaning_zone),
            ("✏️  Редактирай", "info", "Редактиране на избраната зона", self._edit_cleaning_zone),
            ("🗑️  Изтрий", "danger", "Изтриване на избраната зона", self._delete_cleaning_zone),
        ])

        self._refresh_cleaning()

    def _refresh_cleaning(self):
        for row in self.cln_tree.get_children():
            self.cln_tree.delete(row)
        for z in db.get_cleaning_zones(only_active=False):
            freq = "Веднъж дневно" if z["frequency"] == "daily" else "Веднъж седмично"
            active_text = "✅ Да" if z["is_active"] else "❌ Не"
            self.cln_tree.insert("", "end", values=(
                z["id"], z["name"], freq, z["cleaning_time"],
                z["detergent"], active_text,
            ))

    def _add_cleaning_zone(self):
        dialog = CleaningZoneDialog(self.window, title="Добави зона за почистване")
        if dialog.result:
            db.add_cleaning_zone(
                dialog.result["name"], dialog.result["frequency"],
                dialog.result["cleaning_time"], dialog.result["detergent"],
            )
            self._refresh_cleaning()

    def _edit_cleaning_zone(self):
        selected = self.cln_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете зона от списъка.")
            return
        item = self.cln_tree.item(selected[0])
        zone_id = item["values"][0]
        zones = db.get_cleaning_zones(only_active=False)
        z = next((z for z in zones if z["id"] == zone_id), None)
        if not z:
            return
        dialog = CleaningZoneDialog(
            self.window, title="Редактирай зона",
            name=z["name"], frequency=z["frequency"],
            cleaning_time=z["cleaning_time"], detergent=z["detergent"],
        )
        if dialog.result:
            db.update_cleaning_zone(
                zone_id, dialog.result["name"], dialog.result["frequency"],
                dialog.result["cleaning_time"], dialog.result["detergent"],
            )
            self._refresh_cleaning()

    def _delete_cleaning_zone(self):
        selected = self.cln_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Изберете зона.")
            return
        item = self.cln_tree.item(selected[0])
        zone_id, name = item["values"][0], item["values"][1]
        if messagebox.askyesno("Потвърждение", f"Изтриване на '{name}'?"):
            db.delete_cleaning_zone(zone_id)
            self._refresh_cleaning()


# ═══════════════════════════════════════════════════════
# DIALOGS
# ═══════════════════════════════════════════════════════

class EquipmentDialog(tb.Toplevel):
    """Dialog for adding/editing refrigeration equipment."""

    def __init__(self, parent, title, name="", eq_type="fridge", min_temp=2.0, max_temp=5.0):
        super().__init__(parent)
        self.result = None
        self.title(title)
        self.geometry("420x380")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = tb.Frame(self, padding=22)
        frame.pack(fill="both", expand=True)

        tb.Label(frame, text="Име на съоръжението:", font=(FONT, 11)).pack(anchor="w", pady=(0, 3))
        self.name_var = tb.StringVar(value=name)
        tb.Entry(frame, textvariable=self.name_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 12))

        tb.Label(frame, text="Тип:", font=(FONT, 11)).pack(anchor="w", pady=(0, 3))
        self.type_var = tb.StringVar(value=eq_type)
        type_frame = tb.Frame(frame)
        type_frame.pack(fill="x", pady=(0, 12))
        for text, value in [("🧊 Хладилник", "fridge"), ("❄️ Фризер", "freezer"), ("🔥 Друго", "other")]:
            tb.Radiobutton(
                type_frame, text=text, variable=self.type_var,
                value=value, bootstyle="primary-toolbutton"
            ).pack(side="left", padx=2)

        range_frame = tb.Frame(frame)
        range_frame.pack(fill="x", pady=(0, 15))
        tb.Label(range_frame, text="Мин. T°C:", font=(FONT, 11)).pack(side="left")
        self.min_var = tb.StringVar(value=str(min_temp))
        tb.Entry(range_frame, textvariable=self.min_var, font=(FONT, 12), width=8).pack(side="left", padx=(5, 15))
        tb.Label(range_frame, text="Макс. T°C:", font=(FONT, 11)).pack(side="left")
        self.max_var = tb.StringVar(value=str(max_temp))
        tb.Entry(range_frame, textvariable=self.max_var, font=(FONT, 12), width=8).pack(side="left", padx=5)

        btn_frame = tb.Frame(frame)
        btn_frame.pack(fill="x", pady=(5, 0))
        tb.Button(btn_frame, text="💾 Запази", bootstyle="success", command=self._save, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)
        tb.Button(btn_frame, text="✕ Отказ", bootstyle="secondary", command=self.destroy, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)

        self.wait_window()

    def _save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Грешка", "Въведете име на съоръжението.", parent=self)
            return
        try:
            min_t = float(self.min_var.get().replace(",", "."))
            max_t = float(self.max_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Грешка", "Въведете валидни числа за температурите.", parent=self)
            return
        self.result = {"name": name, "eq_type": self.type_var.get(), "min_temp": min_t, "max_temp": max_t}
        self.destroy()


class EmployeeDialog(tb.Toplevel):
    """Dialog for adding/editing employees."""

    def __init__(self, parent, title, first_name="", last_name="", position="", work_type="full", default_shift="1"):
        super().__init__(parent)
        self.result = None
        self.title(title)
        self.geometry("420x460")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = tb.Frame(self, padding=22)
        frame.pack(fill="both", expand=True)

        tb.Label(frame, text="Име:", font=(FONT, 11)).pack(anchor="w")
        self.fn_var = tb.StringVar(value=first_name)
        tb.Entry(frame, textvariable=self.fn_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 10))

        tb.Label(frame, text="Фамилия:", font=(FONT, 11)).pack(anchor="w")
        self.ln_var = tb.StringVar(value=last_name)
        tb.Entry(frame, textvariable=self.ln_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 10))

        tb.Label(frame, text="Длъжност:", font=(FONT, 11)).pack(anchor="w")
        self.pos_var = tb.StringVar(value=position)
        tb.Entry(frame, textvariable=self.pos_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 10))

        tb.Label(frame, text="Работно време:", font=(FONT, 11)).pack(anchor="w")
        self.wt_var = tb.StringVar(value=work_type)
        wt_frame = tb.Frame(frame)
        wt_frame.pack(fill="x", pady=(0, 10))
        tb.Radiobutton(
            wt_frame, text="☀️ Пълен ден (8ч)", variable=self.wt_var,
            value="full", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)
        tb.Radiobutton(
            wt_frame, text="🌙 Половин ден (4ч)", variable=self.wt_var,
            value="half", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)

        tb.Label(frame, text="Смяна:", font=(FONT, 11)).pack(anchor="w")
        self.shift_var = tb.StringVar(value=default_shift)
        shift_frame = tb.Frame(frame)
        shift_frame.pack(fill="x", pady=(0, 15))
        tb.Radiobutton(
            shift_frame, text="📋 Смяна 1 (8:00-12:00)", variable=self.shift_var,
            value="1", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)
        tb.Radiobutton(
            shift_frame, text="📋 Смяна 2 (15:00-19:00)", variable=self.shift_var,
            value="2", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)
        tb.Radiobutton(
            shift_frame, text="📋 Редовна (8:00-16:00)", variable=self.shift_var,
            value="Р", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)

        btn_frame = tb.Frame(frame)
        btn_frame.pack(fill="x")
        tb.Button(btn_frame, text="💾 Запази", bootstyle="success", command=self._save, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)
        tb.Button(btn_frame, text="✕ Отказ", bootstyle="secondary", command=self.destroy, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)

        self.wait_window()

    def _save(self):
        fn = self.fn_var.get().strip()
        ln = self.ln_var.get().strip()
        if not fn or not ln:
            messagebox.showerror("Грешка", "Въведете име и фамилия.", parent=self)
            return
        self.result = {
            "first_name": fn, "last_name": ln,
            "position": self.pos_var.get().strip(),
            "work_type": self.wt_var.get(),
            "default_shift": self.shift_var.get(),
        }
        self.destroy()


class CleaningZoneDialog(tb.Toplevel):
    """Dialog for adding/editing cleaning zones."""

    def __init__(self, parent, title, name="", frequency="daily", cleaning_time="10:00", detergent=""):
        super().__init__(parent)
        self.result = None
        self.title(title)
        self.geometry("420x340")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = tb.Frame(self, padding=22)
        frame.pack(fill="both", expand=True)

        tb.Label(frame, text="Име на зоната:", font=(FONT, 11)).pack(anchor="w")
        self.name_var = tb.StringVar(value=name)
        tb.Entry(frame, textvariable=self.name_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 10))

        tb.Label(frame, text="Честота:", font=(FONT, 11)).pack(anchor="w")
        self.freq_var = tb.StringVar(value=frequency)
        freq_frame = tb.Frame(frame)
        freq_frame.pack(fill="x", pady=(0, 10))
        tb.Radiobutton(
            freq_frame, text="📆 Веднъж дневно", variable=self.freq_var,
            value="daily", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)
        tb.Radiobutton(
            freq_frame, text="📆 Веднъж седмично", variable=self.freq_var,
            value="weekly", bootstyle="primary-toolbutton"
        ).pack(side="left", padx=2)

        tb.Label(frame, text="Час на почистване:", font=(FONT, 11)).pack(anchor="w")
        self.time_var = tb.StringVar(value=cleaning_time)
        tb.Entry(frame, textvariable=self.time_var, font=(FONT, 12), width=10).pack(fill="x", pady=(0, 10))

        tb.Label(frame, text="Препарат:", font=(FONT, 11)).pack(anchor="w")
        self.det_var = tb.StringVar(value=detergent)
        tb.Entry(frame, textvariable=self.det_var, font=(FONT, 12), width=40).pack(fill="x", pady=(0, 15))

        btn_frame = tb.Frame(frame)
        btn_frame.pack(fill="x")
        tb.Button(btn_frame, text="💾 Запази", bootstyle="success", command=self._save, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)
        tb.Button(btn_frame, text="✕ Отказ", bootstyle="secondary", command=self.destroy, width=14,
                  padding=(10, 8)).pack(side="right", padx=3)

        self.wait_window()

    def _save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Грешка", "Въведете име на зоната.", parent=self)
            return
        self.result = {
            "name": name, "frequency": self.freq_var.get(),
            "cleaning_time": self.time_var.get().strip(),
            "detergent": self.det_var.get().strip(),
        }
        self.destroy()
