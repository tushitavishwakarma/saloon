import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, numbers, Border, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import extract
from database import DailyEntry, EntryService, DATA_DIR

EXCEL_PATH = os.path.join(DATA_DIR, "saloon_data.xlsx")

# ---------------------------------------------------------------------------
# Style constants
# ---------------------------------------------------------------------------
HEADER_FONT = Font(name="Calibri", bold=True, size=12, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="4A154B", end_color="4A154B", fill_type="solid")
ROW_FILL_ALT = PatternFill(start_color="F5F0FF", end_color="F5F0FF", fill_type="solid")
ROW_FILL_NORMAL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
CURRENCY_FORMAT = '#,##0.00 "₹"'
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
CELL_ALIGNMENT = Alignment(horizontal="left", vertical="center", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin", color="E0E0E0"),
    right=Side(style="thin", color="E0E0E0"),
    top=Side(style="thin", color="E0E0E0"),
    bottom=Side(style="thin", color="E0E0E0"),
)


def _style_header(ws, headers):
    """Write and style header row."""
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER
    ws.freeze_panes = "A2"


def _auto_width(ws, headers):
    """Auto-adjust column widths."""
    for col_idx, header in enumerate(headers, 1):
        max_len = len(str(header)) + 4
        for row in ws.iter_rows(min_row=2, min_col=col_idx, max_col=col_idx):
            for cell in row:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)) + 2)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len, 50)


def _style_data_row(ws, row_idx, col_count, currency_cols):
    """Apply alternating fill, borders, and currency format to a data row."""
    fill = ROW_FILL_ALT if row_idx % 2 == 0 else ROW_FILL_NORMAL
    for col_idx in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = fill
        cell.border = THIN_BORDER
        cell.alignment = CELL_ALIGNMENT
        if col_idx in currency_cols:
            cell.number_format = CURRENCY_FORMAT


# ---------------------------------------------------------------------------
# Main export function
# ---------------------------------------------------------------------------
def update_excel(db):
    """Regenerate the entire Excel file from DB data."""
    wb = Workbook()

    # ---- Sheet 1: Daily Log ----
    ws1 = wb.active
    ws1.title = "Daily Log"
    daily_headers = ["Date", "Services Done", "Revenue (₹)", "Product Cost (₹)", "Staff Cost (₹)", "Net Profit (₹)"]
    _style_header(ws1, daily_headers)

    entries = db.query(DailyEntry).order_by(DailyEntry.date.asc()).all()
    for row_idx, entry in enumerate(entries, 2):
        # Build services string
        services_text = ", ".join(
            f"{s.service_name} x{s.quantity}" if s.quantity > 1 else s.service_name
            for s in entry.services
        )
        ws1.cell(row=row_idx, column=1, value=entry.date.strftime("%Y-%m-%d"))
        ws1.cell(row=row_idx, column=2, value=services_text)
        ws1.cell(row=row_idx, column=3, value=entry.total_revenue)
        ws1.cell(row=row_idx, column=4, value=entry.product_cost)
        ws1.cell(row=row_idx, column=5, value=entry.staff_cost)
        ws1.cell(row=row_idx, column=6, value=entry.net_profit)
        _style_data_row(ws1, row_idx, 6, {3, 4, 5, 6})

    _auto_width(ws1, daily_headers)

    # ---- Sheet 2: Monthly Summary ----
    ws2 = wb.create_sheet("Monthly Summary")
    monthly_headers = ["Month", "Year", "Total Revenue (₹)", "Total Product Cost (₹)", "Total Staff Cost (₹)", "Net Monthly Profit (₹)"]
    _style_header(ws2, monthly_headers)

    # Aggregate by month
    monthly_data = {}
    for entry in entries:
        key = (entry.date.month, entry.date.year)
        if key not in monthly_data:
            monthly_data[key] = {"revenue": 0, "product": 0, "staff": 0, "profit": 0}
        monthly_data[key]["revenue"] += entry.total_revenue
        monthly_data[key]["product"] += entry.product_cost
        monthly_data[key]["staff"] += entry.staff_cost
        monthly_data[key]["profit"] += entry.net_profit

    month_names = ["", "January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]

    for row_idx, ((month, year), data) in enumerate(sorted(monthly_data.items(), key=lambda x: (x[0][1], x[0][0])), 2):
        ws2.cell(row=row_idx, column=1, value=month_names[month])
        ws2.cell(row=row_idx, column=2, value=year)
        ws2.cell(row=row_idx, column=3, value=data["revenue"])
        ws2.cell(row=row_idx, column=4, value=data["product"])
        ws2.cell(row=row_idx, column=5, value=data["staff"])
        ws2.cell(row=row_idx, column=6, value=data["profit"])
        _style_data_row(ws2, row_idx, 6, {3, 4, 5, 6})

    _auto_width(ws2, monthly_headers)

    # Save
    os.makedirs(DATA_DIR, exist_ok=True)
    wb.save(EXCEL_PATH)
