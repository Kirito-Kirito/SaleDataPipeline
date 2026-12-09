import argparse
import logging
import sys
from pathlib import Path

from src.aggregator import aggregate_transactions
from src.logger_config import setup_logger
from src.reporter import write_excel_report, write_rejected_csv
from src.validator import validate_csv_files


def _discover_csv_files(inputs: list[str] | None, input_dir: str | None) -> list[Path]:
    """Collect target CSV file paths from explicit file paths and/or a directory."""
    discovered: list[Path] = []
    seen: set[Path] = set()

    def _add_path(p: Path) -> None:
        resolved = p.resolve()
        if resolved not in seen:
            seen.add(resolved)
            discovered.append(p)

    if inputs:
        for raw_path in inputs:
            _add_path(Path(raw_path))

    if input_dir:
        dir_path = Path(input_dir)
        if dir_path.exists() and dir_path.is_dir():
            for csv_file in sorted(dir_path.glob("*.csv")):
                _add_path(csv_file)

    return discovered


def build_parser() -> argparse.ArgumentParser:
    """Create and configure the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="sales-pipeline",
        description="Automated Sales & Expense Data Pipeline + Report Generator",
    )
    parser.add_argument(
        "-i",
        "--input",
        nargs="+",
        help="One or more input CSV file paths (e.g., data/raw/sales_sample.csv)",
    )
    parser.add_argument(
        "-d",
        "--input-dir",
        help="Directory containing *.csv files to process (e.g., data/raw)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="output",
        help="Directory where reports and rejected CSV will be saved (default: output)",
    )
    parser.add_argument(
        "--report-name",
        default="sales_report.xlsx",
        help="Output Excel filename inside output-dir (default: sales_report.xlsx)",
    )
    parser.add_argument(
        "--rejected-name",
        default="rejected_rows.csv",
        help="Output rejected rows CSV filename inside output-dir (default: rejected_rows.csv)",
    )
    parser.add_argument(
        "--log-file",
        default="logs/pipeline.log",
        help="Log file path (default: logs/pipeline.log)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 2 if any rows are rejected during validation",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable DEBUG level logging",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Main CLI workflow."""
    parser = build_parser()
    args = parser.parse_args(argv)

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logger = setup_logger(log_file=Path(args.log_file), level=log_level)

    if not args.input and not args.input_dir:
        logger.error("Please provide at least --input or --input-dir.")
        parser.print_help()
        return 1

    csv_files = _discover_csv_files(args.input, args.input_dir)
    if not csv_files:
        logger.error("No CSV files found to process.")
        return 1

    logger.info("Pipeline started with %d target CSV file(s).", len(csv_files))

    try:
        result = validate_csv_files(csv_files=csv_files, logger=logger)
        summary = aggregate_transactions(records=result.valid_records, logger=logger)

        output_dir = Path(args.output_dir)
        report_path = output_dir / args.report_name
        rejected_path = output_dir / args.rejected_name

        write_excel_report(
            summary=summary,
            valid_records=result.valid_records,
            output_path=report_path,
            logger=logger,
        )
        write_rejected_csv(
            error_records=result.error_records,
            output_path=rejected_path,
            logger=logger,
        )
    except Exception as exc:
        logger.exception("Pipeline failed with an unexpected error: %s", exc)
        return 1

    logger.info("Pipeline completed successfully.")

    if args.strict and result.error_records:
        logger.warning(
            "Strict mode enabled and %d rejected row(s) found. Exiting with code 2.",
            len(result.error_records),
        )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())