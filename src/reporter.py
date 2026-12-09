import csv
import logging
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook  # type: ignore[reportMissingModuleSource]
from openpyxl.styles import Alignment, Font, PatternFill  # type: ignore[reportMissingModuleSource]

from src.aggregator import GroupSummary, SalesSummary
from src.models import TransactionRecord, ValidationErrorRecord


def _write_group_table(
    ws,
    title: str,
    group_label: str,
    rows: list[GroupSummary],
    start_row: int,
    header_fill: PatternFill,
    header_font: Font,
) -> int:
    """Write a grouped summary section into an openpyxl worksheet and return next row index."""
    ws.cell(row=start_row, column=1, value=title).font = Font(bold=True, size=12)
    current_row = start_row + 1

    headers = [group_label, "Transactions", "Total Quantity", "Total Amount"]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center" if col_idx > 1 else "left")

    current_row += 1
    for item in rows:
        ws.cell(row=current_row, column=1, value=item.group_key)
        ws.cell(row=current_row, column=2, value=item.transaction_count)
        ws.cell(row=current_row, column=3, value=item.total_quantity)

        amount_cell = ws.cell(row=current_row, column=4, value=float(item.total_amount))
        amount_cell.number_format = "#,##0.00"
        current_row += 1

    return current_row + 1


def write_excel_report(
    summary: SalesSummary,
    valid_records: list[TransactionRecord],
    output_path: Path,
    logger: logging.Logger,
) -> None:
    """Generate a multi-sheet Excel report containing summary and valid transactions."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # 1. Summary Sheet
    summary_ws = wb.active
    summary_ws.title = "Summary"

    summary_ws.cell(row=1, column=1, value="Sales Pipeline Executive Summary").font = Font(
        bold=True, size=14
    )

    kpi_rows = [
        ("Total Valid Transactions", summary.total_transactions, "#,##0"),
        ("Total Quantity Sold", summary.total_quantity, "#,##0"),
        ("Total Sales Amount", float(summary.total_amount), "#,##0.00"),
    ]
    row_idx = 3
    for label, value, num_fmt in kpi_rows:
        summary_ws.cell(row=row_idx, column=1, value=label).font = Font(bold=True)
        val_cell = summary_ws.cell(row=row_idx, column=2, value=value)
        val_cell.number_format = num_fmt
        row_idx += 1

    next_row = row_idx + 1
    next_row = _write_group_table(
        ws=summary_ws,
        title="Sales by Category",
        group_label="Category",
        rows=summary.by_category,
        start_row=next_row,
        header_fill=header_fill,
        header_font=header_font,
    )
    next_row = _write_group_table(
        ws=summary_ws,
        title="Sales by Channel",
        group_label="Channel",
        rows=summary.by_channel,
        start_row=next_row,
        header_fill=header_fill,
        header_font=header_font,
    )
    _write_group_table(
        ws=summary_ws,
        title="Sales by Month",
        group_label="Month (YYYY-MM)",
        rows=summary.by_month,
        start_row=next_row,
        header_fill=header_fill,
        header_font=header_font,
    )

    # Adjust column widths on Summary sheet
    for col in summary_ws.columns:
        col_letter = col[0].column_letter
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        summary_ws.column_dimensions[col_letter].width = max(max_len + 4, 16)

    # 2. Valid Transactions Sheet
    tx_ws = wb.create_sheet(title="Valid Transactions")
    tx_headers = [
        "transaction_id",
        "date",
        "category",
        "product_name",
        "quantity",
        "unit_price",
        "total_amount",
        "channel",
        "source_file",
    ]
    for col_idx, header in enumerate(tx_headers, start=1):
        cell = tx_ws.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font

    for r_idx, rec in enumerate(valid_records, start=2):
        tx_ws.cell(row=r_idx, column=1, value=rec.transaction_id)
        tx_ws.cell(row=r_idx, column=2, value=rec.tx_date.isoformat())
        tx_ws.cell(row=r_idx, column=3, value=rec.category)
        tx_ws.cell(row=r_idx, column=4, value=rec.product_name)
        tx_ws.cell(row=r_idx, column=5, value=rec.quantity)

        price_cell = tx_ws.cell(row=r_idx, column=6, value=float(rec.unit_price))
        price_cell.number_format = "#,##0.00"

        total_cell = tx_ws.cell(row=r_idx, column=7, value=float(rec.total_amount))
        total_cell.number_format = "#,##0.00"

        tx_ws.cell(row=r_idx, column=8, value=rec.channel)
        tx_ws.cell(row=r_idx, column=9, value=rec.source_file)

    for col in tx_ws.columns:
        col_letter = col[0].column_letter
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        tx_ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

    wb.save(output_path)
    logger.info("Excel report written successfully: %s", output_path)


def write_rejected_csv(
    error_records: list[ValidationErrorRecord],
    output_path: Path,
    logger: logging.Logger,
) -> None:
    """Write rejected rows and their validation failure reasons to a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Collect all raw keys dynamically so any extra/missing columns are preserved cleanly
    raw_keys: list[str] = []
    seen_keys: set[str] = set()
    for err in error_records:
        for k in err.raw_data.keys():
            if k not in seen_keys:
                seen_keys.add(k)
                raw_keys.append(k)

    fieldnames = ["source_file", "row_number", "reason", *raw_keys]

    with output_path.open(mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for err in error_records:
            row_out: dict[str, str | int] = {
                "source_file": err.source_file,
                "row_number": err.row_number,
                "reason": err.reason,
            }
            for k in raw_keys:
                row_out[k] = err.raw_data.get(k, "")
            writer.writerow(row_out)

    logger.info("Rejected rows CSV written (%d rows): %s", len(error_records), output_path)