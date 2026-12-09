import logging
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from src.models import TransactionRecord


@dataclass(frozen=True)
class GroupSummary:
    group_key: str
    transaction_count: int
    total_quantity: int
    total_amount: Decimal


@dataclass(frozen=True)
class SalesSummary:
    total_transactions: int
    total_quantity: int
    total_amount: Decimal
    by_category: list[GroupSummary]
    by_channel: list[GroupSummary]
    by_month: list[GroupSummary]


def _aggregate_by_key(
    records: list[TransactionRecord],
    key_extractor,
) -> list[GroupSummary]:
    """Group TransactionRecord items by a dynamic key and compute totals."""
    counts: dict[str, int] = defaultdict(int)
    quantities: dict[str, int] = defaultdict(int)
    amounts: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

    for rec in records:
        key = key_extractor(rec)
        counts[key] += 1
        quantities[key] += rec.quantity
        amounts[key] += rec.total_amount

    summaries = [
        GroupSummary(
            group_key=key,
            transaction_count=counts[key],
            total_quantity=quantities[key],
            total_amount=amounts[key],
        )
        for key in sorted(counts.keys())
    ]
    return summaries


def aggregate_transactions(
    records: list[TransactionRecord],
    logger: logging.Logger,
) -> SalesSummary:
    """Compute overall and grouped sales summaries from valid records."""
    total_transactions = len(records)
    total_quantity = sum((rec.quantity for rec in records), 0)
    total_amount = sum((rec.total_amount for rec in records), Decimal("0"))

    by_category = _aggregate_by_key(records, key_extractor=lambda r: r.category)
    by_channel = _aggregate_by_key(records, key_extractor=lambda r: r.channel)
    by_month = _aggregate_by_key(
        records,
        key_extractor=lambda r: r.tx_date.strftime("%Y-%m"),
    )

    logger.info(
        "Aggregation completed: transactions=%d, total_quantity=%d, total_amount=%s",
        total_transactions,
        total_quantity,
        total_amount,
    )

    return SalesSummary(
        total_transactions=total_transactions,
        total_quantity=total_quantity,
        total_amount=total_amount,
        by_category=by_category,
        by_channel=by_channel,
        by_month=by_month,
    )