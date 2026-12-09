from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class TransactionRecord:
    transaction_id: str
    tx_date: date
    category: str
    product_name: str
    quantity: int
    unit_price: Decimal
    channel: str
    source_file: str

    @property
    def total_amount(self) -> Decimal:
        return Decimal(self.quantity) * self.unit_price

@dataclass(frozen=True)
class ValidationErrorRecord:
    source_file: str
    row_number: int
    raw_data: dict[str, str]
    reason: str


@dataclass
class PipelineResult:
    valid_records: list[TransactionRecord] = field(default_factory=list)
    error_records: list[ValidationErrorRecord] = field(default_factory=list)
    total_rows_read: int = 0