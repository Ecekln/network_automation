import argparse
from pathlib import Path

from automation.monitoring.monitor import (
    DEFAULT_EXCEL_FILE,
    OUTPUT_DIR,
)
from automation.monitoring.scheduler.scheduler import (
    run_scheduler,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Monitoring Service"
    )

    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=60,
        help="Monitoring çalışma aralığı",
    )

    parser.add_argument(
        "--profile",
        choices=["FAST", "FULL"],
        default="FULL",
        help="Monitoring çalışma profili",
    )

    parser.add_argument(
        "--excel",
        default=str(DEFAULT_EXCEL_FILE),
    )

    parser.add_argument(
        "--output",
        default=str(
            OUTPUT_DIR /
            "monitoring_result.json"
        ),
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=5,
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=2,
    )

    args = parser.parse_args()

    print("=" * 60)
    print("NETWORK MONITORING SERVICE")
    print("=" * 60)

    try:

        run_scheduler(
            interval_seconds=args.interval_seconds,
            excel_file=args.excel,
            output_file=args.output,
            timeout=args.timeout,
            retries=args.retries,
            profile=args.profile,
        )

    except KeyboardInterrupt:

        print()
        print(
            "Monitoring Service güvenli şekilde durduruldu."
        )


if __name__ == "__main__":
    main()