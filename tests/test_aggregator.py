import logging
import unittest
from datetime import date
from decimal import Decimal

from src.aggregator import aggregate_transactions
from src.models import TransactionRecord


def _silent_logger() -> logging.Logger:
    logger = logging.getLogger("test_sales_aggregator")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    return logger


def _make_record(
    txn_id: str,
    tx_date: date,
    category: str,
    product: str,
    quantity: int,
    unit_price: str,
    channel: str,
) -> TransactionRecord:
    return TransactionRecord(
        transaction_id=txn_id,
        tx_date=tx_date,
        category=category,
        product_name=product,
        quantity=quantity,
        unit_price=Decimal(unit_price),
        channel=channel,
        source_file="sample.csv",
    )


class TestAggregator(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = _silent_logger()

    def test_empty_records_returns_zero_totals(self) -> None:
        summary = aggregate_transactions([], self.logger)

        self.assertEqual(summary.total_transactions, 0)
        self.assertEqual(summary.total_quantity, 0)
        self.assertEqual(summary.total_amount, Decimal("0"))
        self.assertEqual(summary.by_category, [])
        self.assertEqual(summary.by_channel, [])
        self.assertEqual(summary.by_month, [])

    def test_grouped_totals_and_decimal_precision(self) -> None:
        records = [
            _make_record("T1", date(2026, 11, 1), "Electronics", "Mouse", 2, "2500.25", "Online"),
            _make_record("T2", date(2026, 11, 15), "Electronics", "Keycap", 3, "1000.50", "In-Store"),
            _make_record("T3", date(2026, 12, 2), "Books", "Novel", 1, "1800.00", "Online"),
        ]

        summary = aggregate_transactions(records, self.logger)

        # T1: 5000.50, T2: 3001.50, T3: 1800.00 -> Total: 9802.00
        self.assertEqual(summary.total_transactions, 3)
        self.assertEqual(summary.total_quantity, 6)
        self.assertEqual(summary.total_amount, Decimal("9802.00"))

        cat_map = {g.group_key: g for g in summary.by_category}
        self.assertEqual(cat_map["Electronics"].transaction_count, 2)
        self.assertEqual(cat_map["Electronics"].total_quantity, 5)
        self.assertEqual(cat_map["Electronics"].total_amount, Decimal("8002.00"))
        self.assertEqual(cat_map["Books"].total_amount, Decimal("1800.00"))

        ch_map = {g.group_key: g for g in summary.by_channel}
        self.assertEqual(ch_map["Online"].total_amount, Decimal("6800.50"))
        self.assertEqual(ch_map["In-Store"].total_amount, Decimal("3001.50"))

        month_map = {g.group_key: g for g in summary.by_month}
        self.assertEqual(month_map["2026-11"].total_amount, Decimal("8002.00"))
        self.assertEqual(month_map["2026-12"].total_amount, Decimal("1800.00"))


if __name__ == "__main__":
    unittest.main()