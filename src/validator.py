import csv
import logging
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.models import PipelineResult, TransactionRecord, ValidationErrorRecord

REQUIRED_COLUMNS = [
    "transaction_id",
    "date",
    "category",
    "product_name",
    "quantity",
    "unit_price",
    "channel",
]


def _clean_row(raw_row: dict[str, str | None]) -> dict[str, str]:
    """Normalize keys and strip whitespace from cell values."""
    return {
        (k.strip() if k is not None else ""): (v.strip() if v is not None else "")
        for k, v in raw_row.items()
    }


def _validate_single_row(
    row: dict[str, str],
    row_number: int,
    source_file: str,
    seen_transaction_ids: set[str],
) -> tuple[TransactionRecord | None, str | None]:
    """Validate a single cleaned CSV row.

    Returns:
        (TransactionRecord, None) if valid, or (None, error_reason) if invalid.
    """
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in row]
    if missing_cols:
        return None, f"Missing required columns: {', '.join(missing_cols)}"

    empty_fields = [col for col in REQUIRED_COLUMNS if not row[col]]
    if empty_fields:
        return None, f"Empty required fields: {', '.join(empty_fields)}"

    txn_id = row["transaction_id"]
    if txn_id in seen_transaction_ids:
        return None, f"Duplicate transaction_id '{txn_id}'"

    try:
        tx_date = date.fromisoformat(row["date"])
    except ValueError:
        return None, f"Invalid date format '{row['date']}' (expected YYYY-MM-DD)"

    try:
        quantity = int(row["quantity"])
    except ValueError:
        return None, f"Invalid quantity '{row['quantity']}' (expected integer)"

    if quantity <= 0:
        return None, f"Quantity must be greater than 0, got {quantity}"

    try:
        unit_price = Decimal(row["unit_price"])
    except InvalidOperation:
        return None, f"Invalid unit_price '{row['unit_price']}' (expected decimal number)"

    if not unit_price.is_finite() or unit_price < Decimal("0"):
        return None, f"Unit price must be a non-negative finite number, got {unit_price}"

    seen_transaction_ids.add(txn_id)

    record = TransactionRecord(
        transaction_id=txn_id,
        tx_date=tx_date,
        category=row["category"],
        product_name=row["product_name"],
        quantity=quantity,
        unit_price=unit_price,
        channel=row["channel"],
        source_file=source_file,
    )
    return record, None


def validate_csv_files(csv_files: list[Path], logger: logging.Logger) -> PipelineResult:
    """Read and validate multiple CSV files into a PipelineResult."""
    result = PipelineResult()
    seen_transaction_ids: set[str] = set()

    for file_path in csv_files:
        if not file_path.exists():
            logger.warning("CSV file not found, skipping: %s", file_path)
            continue

        logger.info("Reading CSV file: %s", file_path)
        with file_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)

            if reader.fieldnames is None:
                logger.warning("Empty CSV file (no header): %s", file_path)
                continue

            normalized_headers = [h.strip() for h in reader.fieldnames if h is not None]
            missing_headers = [col for col in REQUIRED_COLUMNS if col not in normalized_headers]
            if missing_headers:
                logger.error(
                    "File %s is missing required columns: %s",
                    file_path.name,
                    ", ".join(missing_headers),
                )
                continue

            # row_number starts at 2 because line 1 is the CSV header
            for row_number, raw_row in enumerate(reader, start=2):
                result.total_rows_read += 1
                cleaned = _clean_row(raw_row)

                record, error_reason = _validate_single_row(
                    row=cleaned,
                    row_number=row_number,
                    source_file=file_path.name,
                    seen_transaction_ids=seen_transaction_ids,
                )

                if record is not None:
                    result.valid_records.append(record)
                else:
                    result.error_records.append(
                        ValidationErrorRecord(
                            source_file=file_path.name,
                            row_number=row_number,
                            raw_data=cleaned,
                            reason=error_reason or "Unknown validation error",
                        )
                    )
                    logger.warning(
                        "Rejected row %d in %s: %s",
                        row_number,
                        file_path.name,
                        error_reason,
                    )

    logger.info(
        "Validation finished: total_rows=%d, valid=%d, rejected=%d",
        result.total_rows_read,
        len(result.valid_records),
        len(result.error_records),
    )
    return result