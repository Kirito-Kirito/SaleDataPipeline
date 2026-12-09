# Automated Sales & Expense Data Pipeline (CLI)

A pure Python command-line ETL and reporting pipeline designed to ingest raw sales CSV files, validate and deduplicate records, aggregate metrics with exact decimal arithmetic, and generate multi-sheet Excel reports alongside rejected-row audit files.

## Key Features
- **Strict Data Validation & Deduplication**: Validates required columns, non-empty fields, ISO calendar dates (`YYYY-MM-DD`), positive integer quantities, and non-negative finite `Decimal` unit prices while rejecting duplicate `transaction_id` entries.
- **Audit-Friendly Error Handling**: Invalid rows do not crash the pipeline; they are logged with line numbers and exported to `output/rejected_rows.csv` with explicit failure reasons.
- **Exact Financial Aggregation**: Uses `decimal.Decimal` (avoiding floating-point rounding drift) to compute overall totals and breakdowns by **Category**, **Channel**, and **Month (`YYYY-MM`)**.
- **Multi-Sheet Excel Reporting**: Generates `output/sales_report.xlsx` containing a formatted `Summary` sheet and a `Valid Transactions` sheet.
- **Dual Logging**: Writes structured logs to both the console and `logs/pipeline.log`.

## Project Structure
```text
sales-data-pipeline/
├── data/raw/             # Raw input CSV files
├── output/               # Generated Excel reports and rejected CSVs
├── logs/                 # Pipeline execution logs
├── src/
│   ├── models.py         # Immutable dataclasses & pipeline result containers
│   ├── logger_config.py  # Console + file logger setup
│   ├── validator.py      # CSV ingestion, cleaning, validation & deduplication
│   ├── aggregator.py     # Grouped summary calculations
│   ├── reporter.py       # Excel (.xlsx) and rejected CSV writers
│   └── cli.py            # argparse CLI entry point
└── tests/
    ├── test_validator.py
    └── test_aggregator.py
```

# Setup & Usage
```bash
pip install -r requirements.txt
python -m src.cli --input data/raw/sales_sample.csv
```

# Running Unit Tests
```bash
python -m unittest discover -s tests -v
```