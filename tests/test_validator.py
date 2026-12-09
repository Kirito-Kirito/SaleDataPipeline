import logging
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.validator import validate_csv_files


def _silent_logger() -> logging.Logger:
    logger = logging.getLogger("test_sales_pipeline")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    return logger


class TestValidator(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.logger = _silent_logger()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write_csv(self, filename: str, content: str) -> Path:
        file_path = self.base_path / filename
        file_path.write_text(content.strip() + "\n", encoding="utf-8")
        return file_path

    def test_valid_rows_and_whitespace_cleaning(self) -> None:
        csv_path = self._write_csv(
            "valid.csv",
            """
            transaction_id,date,category,product_name,quantity,unit_price,channel
             TXN-101 , 2026-11-01 , Electronics , Wireless Mouse , 2 , 2500.50 , Online
            TXN-102,2026-11-02,Books,Python Guide,1,3200,In-Store
            """,
        )

        result = validate_csv_files([csv_path], self.logger)

        self.assertEqual(result.total_rows_read, 2)
        self.assertEqual(len(result.valid_records), 2)
        self.assertEqual(len(result.error_records), 0)

        first = result.valid_records[0]
        self.assertEqual(first.transaction_id, "TXN-101")
        self.assertEqual(first.tx_date, date(2026, 11, 1))
        self.assertEqual(first.quantity, 2)
        self.assertEqual(first.unit_price, Decimal("2500.50"))
        self.assertEqual(first.total_amount, Decimal("5001.00"))
        self.assertEqual(first.source_file, "valid.csv")

    def test_rejects_duplicate_and_invalid_values(self) -> None:
        csv_path = self._write_csv(
            "mixed.csv",
            """
            transaction_id,date,category,product_name,quantity,unit_price,channel
            TXN-001,2026-11-01,Electronics,Mouse,1,1000,Online
            TXN-001,2026-11-01,Electronics,Mouse,1,1000,Online
            TXN-002,2026-13-01,Electronics,Keyboard,1,2000,Online
            TXN-003,2026-11-03,Electronics,Monitor,0,15000,Online
            TXN-004,2026-11-04,Electronics,Cable,2,-500,Online
            TXN-005,2026-11-05,Electronics,Hub,2,not_a_number,Online
            TXN-006,,Electronics,Webcam,1,3000,Online
            """,
        )

        result = validate_csv_files([csv_path], self.logger)

        self.assertEqual(result.total_rows_read, 7)
        self.assertEqual(len(result.valid_records), 1)
        self.assertEqual(len(result.error_records), 6)

        reasons = [err.reason for err in result.error_records]
        self.assertTrue(any("Duplicate transaction_id" in r for r in reasons))
        self.assertTrue(any("Invalid date format" in r for r in reasons))
        self.assertTrue(any("Quantity must be greater than 0" in r for r in reasons))
        self.assertTrue(any("Unit price must be a non-negative" in r for r in reasons))
        self.assertTrue(any("Invalid unit_price" in r for r in reasons))
        self.assertTrue(any("Empty required fields" in r for r in reasons))

    def test_missing_file_and_missing_header(self) -> None:
        missing_file = self.base_path / "does_not_exist.csv"
        bad_header_file = self._write_csv(
            "bad_header.csv",
            """
            transaction_id,date,category
            TXN-001,2026-11-01,Electronics
            """,
        )

        result = validate_csv_files([missing_file, bad_header_file], self.logger)

        self.assertEqual(result.total_rows_read, 0)
        self.assertEqual(len(result.valid_records), 0)
        self.assertEqual(len(result.error_records), 0)


if __name__ == "__main__":
    unittest.main()