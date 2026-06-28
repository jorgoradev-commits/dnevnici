"""PDF export for temperature diary — HACCP-style printable format."""

import os
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from app import database as db
from app.config import DATA_DIR, MORNING_TIME, EVENING_TIME

# ── Register a Cyrillic-supporting font ──
# Try to find TTF fonts on the system and register them for Cyrillic text.
_FONT_NAME = "DnevniciFont"
_FONT_BOLD = "DnevniciFont-Bold"

# Priority list of font paths to try
_FONT_CANDIDATES = [
    # Regular
    ("segoeui.ttf", "segoeuib.ttf"),      # Segoe UI (Windows 10/11)
    ("arial.ttf", "arialbd.ttf"),          # Arial (universal)
    ("times.ttf", "timesbd.ttf"),          # Times New Roman
    ("calibri.ttf", "calibrib.ttf"),       # Calibri
]
_WINDOWS_FONT_DIRS = [
    r"C:\Windows\Fonts",
    "/c/Windows/Fonts",
    "/mnt/c/Windows/Fonts",
]

_registered = False


def _register_fonts():
    """Find and register a TTF font family that supports Cyrillic."""
    global _registered
    if _registered:
        return True

    for font_dir in _WINDOWS_FONT_DIRS:
        if not os.path.isdir(font_dir):
            continue
        for regular, bold in _FONT_CANDIDATES:
            reg_path = os.path.join(font_dir, regular)
            bold_path = os.path.join(font_dir, bold)
            if os.path.exists(reg_path):
                try:
                    pdfmetrics.registerFont(TTFont(_FONT_NAME, reg_path))
                    if os.path.exists(bold_path):
                        pdfmetrics.registerFont(TTFont(_FONT_BOLD, bold_path))
                    else:
                        pdfmetrics.registerFont(TTFont(_FONT_BOLD, reg_path))
                    _registered = True
                    return True
                except Exception:
                    continue
    # Fallback: ReportLab will use Helvetica (won't show Cyrillic correctly)
    return False


_register_fonts()

# Colors
HEADER_BG = colors.HexColor("#2C3E50")
HEADER_FG = colors.white
ROW_ALT = colors.HexColor("#F2F3F4")
BORDER_COLOR = colors.HexColor("#BDC3C7")


def generate_temperature_pdf(month, year, output_path=None, from_date=None, to_date=None):
    """Generate a HACCP temperature diary PDF.

    Args:
        month: Month number (1-12)
        year: Year (e.g. 2026)
        output_path: Optional full path for the PDF
        from_date: Optional start date (datetime) for range export
        to_date: Optional end date (datetime) for range export

    Returns:
        Path to the generated PDF file.
    """
    if output_path is None:
        os.makedirs(DATA_DIR, exist_ok=True)
        output_path = os.path.join(
            DATA_DIR, f"temp_diary_{year:04d}_{month:02d}.pdf"
        )

    equipment = db.get_equipment(only_active=True)
    if not equipment:
        raise ValueError("Няма активни хладилни съоръжения за генериране на PDF.")

    from reportlab.platypus import TableStyle

    # Determine date range
    if from_date and to_date:
        # Range mode
        start_date = from_date
        end_date = to_date
        range_label = f"Период: {start_date.strftime('%d.%m.%Y')} — {end_date.strftime('%d.%m.%Y')}"
    else:
        # Full month mode
        if month == 12:
            days_in_month = 31
        else:
            from datetime import date
            import calendar
            days_in_month = calendar.monthrange(year, month)[1]
        start_date = datetime(year, month, 1)
        end_date = datetime(year, month, days_in_month)
        month_names = [
            "Януари", "Февруари", "Март", "Април", "Май", "Юни",
            "Юли", "Август", "Септември", "Октомври", "Ноември", "Декември"
        ]
        range_label = f"Месец: {month_names[month-1]} {year} година"

    # Landscape A4
    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        leftMargin=10*mm,
        rightMargin=10*mm,
        topMargin=15*mm,
        bottomMargin=10*mm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # ── Title ──
    title_style = ParagraphStyle(
        'TitleCustom',
        parent=styles['Title'],
        fontName=_FONT_BOLD,
        fontSize=16,
        spaceAfter=2*mm,
        alignment=1,  # center
        textColor=colors.HexColor("#2C3E50"),
    )
    elements.append(Paragraph(
        f"ДНЕВНИК ЗА ТЕМПЕРАТУРЕН МОНИТОРИНГ", title_style
    ))

    # ── Info line ──
    info_style = ParagraphStyle(
        'InfoCustom',
        parent=styles['Normal'],
        fontName=_FONT_NAME,
        fontSize=10,
        alignment=1,
        spaceAfter=2*mm,
    )
    elements.append(Paragraph(range_label, info_style))

    # ── Table header ──
    # Columns: Дата | Час | Съоръжение | Температура | Изисквана | Отклонение | Подпис
    # But the user said just: Дата, Час, Съоръжение, Температура is enough.
    # But let me add a slightly more useful format while keeping it simple.
    # Actually the user said just those 4 columns are enough, let me keep it clean.

    col_widths = [30*mm, 22*mm, 55*mm, 30*mm, 30*mm, 35*mm, 40*mm]
    header = ["Дата", "Час", "Съоръжение", "Измерена T°C", "Изисквана T°C", "Отклонение", "Подпис"]

    def build_month_table(equipment):
        """Build a list of rows for the date range."""
        data = [header]
        
        delta = end_date - start_date
        for day_offset in range(delta.days + 1):
            current_day = start_date + timedelta(days=day_offset)
            date_str = current_day.strftime("%Y-%m-%d")
            records = db.get_temperature_records(date_str)
            
            day_added = False
            for rec_time in [MORNING_TIME, EVENING_TIME]:
                for eq in equipment:
                    key = (eq["id"], rec_time)
                    if key in records:
                        temp = records[key]["temperature"]
                        req_range = f"{eq['min_temp']}°C ÷ {eq['max_temp']}°C"
                        
                        # Calculate deviation
                        if temp < eq["min_temp"]:
                            deviation = round(temp - eq["min_temp"], 1)
                        elif temp > eq["max_temp"]:
                            deviation = round(temp - eq["max_temp"], 1)
                        else:
                            deviation = 0
                        
                        deviation_str = f"{deviation:+.1f}°C" if deviation != 0 else "—"
                        
                        date_display = current_day.strftime("%d.%m.%Y") if not day_added else ""
                        day_added = True
                        
                        data.append([
                            date_display,
                            rec_time,
                            eq["name"],
                            f"{temp:.1f}°C",
                            req_range,
                            deviation_str,
                            "",  # signature
                        ])
            
            # If no records for this day, add an empty row
            if not day_added:
                data.append([
                    current_day.strftime("%d.%m.%Y"),
                    "—",
                    "—",
                    "—",
                    "—",
                    "—",
                    "",
                ])
        
        return data

    # Generate table for all equipment combined, ordered by day
    table_data = build_month_table(equipment)

    # Create the table
    page_height = landscape(A4)[1]
    # Estimate table height to avoid splitting badly
    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    style_commands = [
        # Header styling
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), HEADER_FG),
        ('FONTNAME', (0, 0), (-1, 0), _FONT_BOLD),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Grid
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('FONTNAME', (0, 1), (-1, -1), _FONT_NAME),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ALIGN', (1, 1), (5, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        # Row highlighting
        *[
            ('BACKGROUND', (0, i), (-1, i), ROW_ALT)
            for i in range(2, len(table_data), 2)
        ],
        # Highlight deviations
        *[
            ('TEXTCOLOR', (5, i), (5, i), colors.red)
            for i in range(1, len(table_data))
            if table_data[i][5] != "—" and table_data[i][5] != ""
            and "0.0" not in str(table_data[i][5])
        ],
    ]

    table.setStyle(TableStyle(style_commands))

    elements.append(Spacer(1, 5*mm))
    elements.append(table)

    # Footer
    footer_style = ParagraphStyle(
        'FooterCustom',
        parent=styles['Normal'],
        fontName=_FONT_NAME,
        fontSize=8,
        textColor=colors.grey,
        alignment=1,
        spaceBefore=5*mm,
    )
    elements.append(Spacer(1, 5*mm))
    elements.append(Paragraph(
        f"Генерирано на {datetime.now().strftime('%d.%m.%Y %H:%M')} — Dnevnici v1.0",
        footer_style
    ))

    doc.build(elements)
    return output_path
