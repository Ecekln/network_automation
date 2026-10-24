import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from automation.monitoring.dispatcher.collector_dispatcher import (
    dispatch_collector,
)
from automation.monitoring.monitor import (
    DEFAULT_EXCEL_FILE,
    load_devices,
)
from automation.monitoring.policies.policy_manager import (
    DEFAULT_POLICY_FILE,
    load_policy,
)
from concurrent.futures import (
    Future,
    ThreadPoolExecutor,
)
from threading import Event, Lock
from automation.monitoring.state.device_state_manager import (
    save_monitoring_state,
    update_device_state,
)
from automation.monitoring.alerts.alert_logger import (
    write_alert_log,
)


DEVICE_LOCKS: dict[str, Lock] = {}
DEVICE_LOCKS_GUARD = Lock()


def get_device_lock(
    ip_address: str,
) -> Lock:
    with DEVICE_LOCKS_GUARD:
        lock = DEVICE_LOCKS.get(
            ip_address
        )

        if lock is None:
            lock = Lock()
            DEVICE_LOCKS[
                ip_address
            ] = lock

        return lock

def should_run(
    last_run: float | None,
    interval_seconds: int,
    now: float,
) -> bool:
    if last_run is None:
        return True

    return (
        now - last_run
        >= interval_seconds
    )

def run_collector_job(
    collector_name: str,
    devices: list[dict[str, Any]],
    timeout: int,
    retries: int,
) -> None:
    print("\n" + "=" * 60)
    print(
        f"Collector çalışıyor: "
        f"{collector_name}"
    )
    print(
        f"Zaman: "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    for device in devices:
        snmp_enabled = device.get(
            "SNMP_Enable",
            False,
        )

        if not snmp_enabled:
            continue

        hostname = str(
            device["Hostname"]
        )

        ip_address = str(
            device["IP_Address"]
        )

        device_lock = get_device_lock(
            ip_address
        )

        print(
            f"  Cihaz: {hostname}"
        )

        try:
            with device_lock:
                vendor = str(
                    device["Vendor"]
                ).strip().lower()

                result = dispatch_collector(
                    collector_name=collector_name,
                    ip=ip_address,
                    vendor=vendor,
                    community=str(
                        device["SNMP_Community"]
                    ).strip(),
                    timeout=timeout,
                    retries=retries,
                )

                update_device_state(
                    hostname=hostname,
                    ip_address=ip_address,
                    vendor=vendor,
                    collector_result=result,
                )

                if collector_name == "interface_status":

                    for alert in updated_state.get(
                        "alerts",
                        [],
                    ):

                        if (
                            alert.get("type")
                            == "INTERFACE_STATUS_CHANGED"
                        ):

                            event_record = {
                                **alert,
                                "status": "EVENT",
                            }
  
                            write_alert_log(
                                event_record
                            )


                save_monitoring_state(
                    "automation/monitoring/output/"
                    "monitoring_result.json"
                )

                print(
                    f"    SUCCESS: "
                    f"{result['collector']}"
                )

        except Exception as error:
            print(
                f"    FAILED: "
                f"{type(error).__name__}: "
                f"{error}"
            )

def run_policy_scheduler(
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
    policy_file: str | Path = DEFAULT_POLICY_FILE,
    timeout: int = 5,
    retries: int = 2,
    stop_event: Event | None = None,
) -> None:

    if stop_event is None:
        stop_event = Event()

    last_run: dict[str, float | None] = {}

    running_jobs: dict[str, Future[Any]] = {}

    executor = ThreadPoolExecutor(
        max_workers=6,
    )

    print("=" * 60)
    print("POLICY BASED MONITORING SERVICE")
    print("=" * 60)

    try:

        while not stop_event.is_set():

            policy = load_policy(
                policy_file
            )

            if not policy["enabled"]:

                print(
                    "Monitoring policy devre dışı. "
                    "Tekrar kontrol edilecek."
                )

                stopped = stop_event.wait(
                    policy[
                        "scheduler_check_interval_seconds"
                    ]
                )

                if stopped:
                    break

                continue

            devices = load_devices(
                excel_file
            )

            now = time.monotonic()

            for (
                collector_name,
                collector_policy
            ) in policy["collectors"].items():

                if not collector_policy[
                    "enabled"
                ]:
                    continue

                interval_seconds = (
                    collector_policy[
                        "interval_seconds"
                    ]
                )

                if not should_run(
                    last_run.get(
                        collector_name
                    ),
                    interval_seconds,
                    now,
                ):
                    continue

                existing_job = (
                    running_jobs.get(
                        collector_name
                    )
                )

                if (
                    existing_job is not None
                    and not existing_job.done()
                ):
                    print(
                        f"{collector_name} "
                        "zaten çalışıyor, "
                        "bu tur atlandı."
                    )

                    continue

                last_run[
                    collector_name
                ] = now

                future = executor.submit(
                    run_collector_job,
                    collector_name,
                    devices,
                    timeout,
                    retries,
                )

                running_jobs[
                    collector_name
                ] = future

            check_interval = policy[
                "scheduler_check_interval_seconds"
            ]

            stopped = stop_event.wait(
                check_interval
            )

            if stopped:
                break

    finally:

        executor.shutdown(
            wait=True
        )

        print(
            "Policy scheduler durduruldu."
        )


def main() -> None:
    try:
        run_policy_scheduler()

    except KeyboardInterrupt:
        print(
            "\nPolicy scheduler "
            "güvenli şekilde durduruldu."
        )


if __name__ == "__main__":
    main()
