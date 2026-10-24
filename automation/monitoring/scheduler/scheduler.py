import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

from automation.monitoring.monitor import (
    DEFAULT_EXCEL_FILE,
    OUTPUT_DIR,
    print_monitoring_summary,
    run_monitoring_once,
)
from automation.monitoring.service.run_lock import (
    MonitoringAlreadyRunningError,
)
from automation.monitoring.scheduler.scheduler_logger import (
    write_scheduler_log,
)

DEFAULT_INTERVAL_SECONDS = 60


def run_scheduler(
    interval_seconds: int = DEFAULT_INTERVAL_SECONDS,
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
    output_file: str | Path = (
        OUTPUT_DIR / "monitoring_result.json"
    ),
    timeout: int = 3,
    retries: int = 1,
    run_once: bool = False,
    profile: str = "FULL",
) -> None:
    if interval_seconds < 1:
        raise ValueError(
            "Scheduler aralığı en az 1 saniye olmalıdır."
        )

    print("=" * 60)
    print("MONITORING SCHEDULER BAŞLATILDI")
    print("=" * 60)
    print(f"Çalışma aralığı: {interval_seconds} saniye")
    print("Durdurmak için Ctrl+C kullan.")
    print()

    while True:
        scheduler_time = datetime.now(
            timezone.utc
        ).isoformat()

        write_scheduler_log(
            {
                "event": "STARTED",
                "scheduler_time": scheduler_time,
                "interval_seconds": interval_seconds,
                "profile": profile.strip().upper(),
            }
        )

        print(
            f"\nScheduler turu başlıyor: "
            f"{scheduler_time}"
        )

        try:
            summary = run_monitoring_once(
                excel_file=excel_file,
                output_file=output_file,
                timeout=timeout,
                retries=retries,
                profile=profile,
            )

            print_monitoring_summary(summary)

            write_scheduler_log(
                {
                    "event": "FINISHED",
                    "status": summary["status"],
                    "duration_seconds": summary[ "duration_seconds" ],
                    "total_devices": summary[ "total_devices" ],
                    "reachable": summary[ "reachable" ],
                    "unreachable": summary["unreachable" ],
                    "total_alerts": summary["total_alerts"],
                    "profile": summary["profile"],
                }
            )

        except MonitoringAlreadyRunningError as error:
            print(
                "Scheduler bu turu atladı: "
                f"{error}"
            )

            write_scheduler_log(
                {
                    "event": "SKIPPED_LOCKED",
                    "status": "SKIPPED",
                    "error_type": type(error).__name__,
                    "message": str(error),
                }
            )

        except Exception as error:
            print(
                f"Scheduler turu başarısız: "
                f"{type(error).__name__}: {error}"
            )

            write_scheduler_log(
                {
                    "event": "FAILED",
                    "status": "FAILED",
                    "error_type": type(error).__name__,
                    "message": str(error),
                }
            )

        if run_once:
            print(
                "Tek seferlik scheduler testi tamamlandı."
            )
            break

        print(
            f"Sonraki tur için "
            f"{interval_seconds} saniye bekleniyor..."
        )

        time.sleep(interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "SNMP monitoring işlemini belirli "
            "aralıklarla çalıştırır."
        )
    )

    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=DEFAULT_INTERVAL_SECONDS,
        help=(
            "Monitoring turları arasındaki "
            "bekleme süresi."
        ),
    )

    parser.add_argument(
        "--profile",
        choices=["FAST", "FULL"],
        default="FULL",
        help=(
            "Monitoring profili. "
            "FAST hızlı kontrolleri, "
            "FULL tüm collector'ları çalıştırır."
        ),
    )

    parser.add_argument(
        "--excel",
        default=str(DEFAULT_EXCEL_FILE),
        help="Excel envanter dosyası.",
    )

    parser.add_argument(
        "--output",
        default=str(
            OUTPUT_DIR / "monitoring_result.json"
        ),
        help="Monitoring çıktı dosyası.",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=3,
        help="SNMP timeout süresi.",
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=1,
        help="SNMP tekrar sayısı.",
    )

    parser.add_argument(
        "--run-once",
        action="store_true",
        help=(
            "Scheduler yapısını yalnızca "
            "bir tur çalıştırarak test eder."
        ),
    )

    args = parser.parse_args()

    try:
        run_scheduler(
            interval_seconds=args.interval_seconds,
            excel_file=args.excel,
            output_file=args.output,
            timeout=args.timeout,
            retries=args.retries,
            run_once=args.run_once,
            profile=args.profile,
        )

    except KeyboardInterrupt:
        print("\nScheduler kullanıcı tarafından durduruldu.")


if __name__ == "__main__":
    main()
