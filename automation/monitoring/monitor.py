import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from automation.utils.excel_reader import read_devices

from automation.monitoring.collectors.interface_collector import (
    InterfaceCollector,
)
from automation.monitoring.collectors.system_collector import (
    SystemCollector,
)
from automation.monitoring.snmp.snmp_client import SNMPClient
from automation.monitoring.monitor_logger import (
    write_monitoring_log,
)
from automation.monitoring.alerts.alert_manager import (
    evaluate_alerts,
)
from automation.monitoring.alerts.critical_interface_alert import (
    evaluate_interface_down_alerts,
)
from automation.monitoring.alerts.alert_logger import (
    write_alert_log,
)
from automation.monitoring.collectors.bandwidth_collector import (
    BandwidthCollector,
)
from automation.monitoring.collectors.interface_error_collector import (
    InterfaceErrorCollector,
)
import time
from automation.monitoring.scheduler.run_logger import (
    write_monitoring_run_log,
)
from automation.monitoring.service.run_lock import (
    MonitoringRunLock,
)
from automation.monitoring.alerts.alert_state_manager import (
    update_alert_states,
)

OUTPUT_DIR = Path("automation/monitoring/output")

DEFAULT_EXCEL_FILE = Path(
    "automation/devices/configurations.xlsx"
)

def load_devices(
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
) -> list[dict[str, Any]]:
    return read_devices(excel_file)

def collect_inventory(
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
    timeout: int = 3,
    retries: int = 1,
    profile: str = "FULL",
) -> list[dict[str, Any]]:
    devices = load_devices(excel_file)

    results = []
    all_alerts = []

    for device in devices:
        print(
            f"İşleniyor: {device['Hostname']} "
            f"({device['Vendor']})"
        )

        snmp_enabled = device.get(
            "SNMP_Enable",
            False,
        )

        if not snmp_enabled:
            skipped_result = {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "device": {
                    "hostname": device["Hostname"],
                    "ip_address": str(
                        device["IP_Address"]
                    ),
                    "vendor": str(
                        device["Vendor"]
                    ).strip().lower(),
                    "status": "SKIPPED",
                },
                "message": (
                    "Excel dosyasında SNMP_Enable "
                    "aktif değil."
                ),
            }

            results.append(skipped_result)
            write_monitoring_log(skipped_result)

            print("Atlandı: SNMP_Enable aktif değil.")
            continue

        try:
            result = collect_device_data(
                ip=str(device["IP_Address"]),
                vendor=str(device["Vendor"]).strip().lower(),
                community=str(device["SNMP_Community"]).strip(),
                timeout=timeout,
                retries=retries,
                profile=profile,
            )

            results.append(result)
            write_monitoring_log(result)

            all_alerts.extend(
                result.get("alerts", [])
            )

            print(
                f"Başarılı: "
                f"{result['device']['hostname']}"
            )

        except Exception as error:
            error_result = {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "device": {
                    "hostname": device["Hostname"],
                    "ip_address": str(
                        device["IP_Address"]
                    ),
                    "vendor": str(
                        device["Vendor"]
                    ).lower(),
                    "status": "UNREACHABLE",
                },
                "error": {
                    "type": type(error).__name__,
                    "message": str(error),
                },
            }

            error_result["alerts"] = evaluate_alerts(
                error_result
            )

            results.append(error_result)
            write_monitoring_log(error_result)

            all_alerts.extend(
                error_result.get("alerts", [])
            )

            print(
                f"Hata: {type(error).__name__}: "
                f"{error}"
            )
    
   

    alert_state_result = update_alert_states(
        all_alerts,
    ) 

    for alert in alert_state_result["opened"]: 
        write_alert_log(alert)

    for alert in alert_state_result["resolved"]:
        write_alert_log(alert)


    return results

def save_inventory_result(
    results: list[dict[str, Any]],
    output_file: str | Path = (
        OUTPUT_DIR / "monitoring_result.json"
    ),
) -> Path:
    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    reachable_count = sum(
        1
        for result in results
        if result["device"]["status"] == "REACHABLE"
    )

    unreachable_count = sum(
        1
        for result in results
        if result["device"]["status"] == "UNREACHABLE"
    )

    skipped_count = sum(
        1
        for result in results
        if result["device"]["status"] == "SKIPPED"
    )

    total_alerts = sum(
        len(result.get("alerts", []))
        for result in results
    )

    monitoring_result = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": {
            "total_devices": len(results),
            "reachable": reachable_count,
            "unreachable": unreachable_count,
            "skipped": skipped_count,
            "total_alerts": total_alerts,
        },
        "devices": results,
    }

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            monitoring_result,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return output_path

def collect_device_data(
    ip: str,
    vendor: str,
    community: str,
    port: int = 161,
    timeout: int = 3,
    retries: int = 1,
    profile: str = "FULL",
) -> dict[str, Any]:
    snmp = SNMPClient(
        ip=ip,
        community=community,
        port=port,
        timeout=timeout,
        retries=retries,
    )
    normalized_profile = profile.strip().upper()

    if normalized_profile not in {
        "FAST",
        "FULL",
    }:
        raise ValueError(
            "Geçersiz monitoring profili: "
            f"{profile}"
        )

    system_collector = SystemCollector(
        snmp=snmp,
        vendor=vendor,
    )
    

    interface_collector = InterfaceCollector(
        snmp_client=snmp,
        vendor=vendor,
    )

    bandwidth_collector = BandwidthCollector(
        snmp_client=snmp,
        interval_seconds=5.0,
    )

    interface_error_collector = InterfaceErrorCollector(
        snmp_client=snmp,
        interval_seconds=5.0,
    )

    system_data = system_collector.collect()
    interfaces = interface_collector.collect()

    if normalized_profile == "FULL":
        bandwidth_by_index = (
            bandwidth_collector.collect()
        )

        errors_by_index = (
            interface_error_collector.collect()
        )

    else:
        bandwidth_by_index = {}
        errors_by_index = {}


    for interface in interfaces:
        interface_index = interface.get("index")

        interface["bandwidth"] = bandwidth_by_index.get(
            interface_index,
            {
                "sample_interval_seconds": None,
                "in_bps": None,
                "out_bps": None,
                "in_mbps": None,
                "out_mbps": None,
                "capacity_mbps": None,
                "utilization_percent": None,
            },
        )

        interface["errors"] = errors_by_index.get(
        interface_index,
        {
            "sample_interval_seconds": None,
            "in_errors_total": None,
            "out_errors_total": None,
            "in_discards_total": None,
            "out_discards_total": None,
            "in_errors_delta": None,
            "out_errors_delta": None,
            "in_discards_delta": None,
            "out_discards_delta": None,
            "total_delta": 0,
            "new_errors_detected": False,
        },
    )

    up_count = sum(
        1
        for interface in interfaces
        if interface["status"] == "UP"
    )

    down_count = sum(
        1
        for interface in interfaces
        if interface["status"] == "DOWN"
    )

    result = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "profile": normalized_profile,
        "device": {
            "ip_address": ip,
            "hostname": system_data["hostname"],
            "vendor": vendor.lower(),
            "status": "REACHABLE",
        },
        "system": {
            "model": system_data.get("model"),
            "os_version": system_data.get("os_version"),
            "serial_number": system_data.get("serial_number"),
            "description": system_data.get("description"),

            "uptime_ticks": system_data["uptime_ticks"],
            "uptime": system_data["uptime"],
            "cpu_percent": system_data["cpu_percent"],
            "memory": system_data["memory"],
        },
        "interface_summary": {
            "total": len(interfaces),
            "up": up_count,
            "down": down_count,
            "other": len(interfaces) - up_count - down_count,
        },
        "interfaces": interfaces,
    }

    result["alerts"] = evaluate_alerts(
        result
    )

    result["alerts"].extend(
        evaluate_interface_down_alerts(
            result
        )
    )

    return result 

def save_result(
    result: dict[str, Any],
    output_file: str | None = None,
) -> Path:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if output_file:
        output_path = Path(output_file)
    else:
        hostname = result["device"]["hostname"]
        safe_hostname = str(hostname).replace(
            "/",
            "_",
        )

        output_path = OUTPUT_DIR / (
            f"{safe_hostname}_monitoring.json"
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return output_path

def _run_monitoring_once_unlocked(
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
    output_file: str | Path = (
        OUTPUT_DIR / "monitoring_result.json"
    ),
    timeout: int = 3,
    retries: int = 1,
    profile: str = "FULL",
) -> dict[str, Any]:

    started_at = datetime.now(timezone.utc)
    start_time = time.monotonic() 

    results = collect_inventory(
        excel_file=excel_file,
        timeout=timeout,
        retries=retries,
        profile=profile,
    )

    output_path = save_inventory_result(
        results=results,
        output_file=output_file,
    )

    reachable_count = sum(
        1
        for result in results
        if result["device"]["status"] == "REACHABLE"
    )

    unreachable_count = sum(
        1
        for result in results
        if result["device"]["status"] == "UNREACHABLE"
    )

    skipped_count = sum(
        1
        for result in results
        if result["device"]["status"] == "SKIPPED"
    )

    total_alerts = sum(
        len(result.get("alerts", []))
        for result in results
    )

    finished_at = datetime.now(timezone.utc)
    duration_seconds = time.monotonic() - start_time

    summary = {
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "duration_seconds": round(
            duration_seconds,
            3,
        ),
        "status": "SUCCESS",
        "total_devices": len(results),
        "reachable": reachable_count,
        "unreachable": unreachable_count,
        "skipped": skipped_count,
        "total_alerts": total_alerts,
        "output_file": str(output_path),
        "results": results,
        "profile": profile.strip().upper(),
    }

    write_monitoring_run_log(
        {
            key: value
            for key, value in summary.items()
            if key != "results"
        }
    )

    return summary



def run_monitoring_once(
    excel_file: str | Path = DEFAULT_EXCEL_FILE,
    output_file: str | Path = (
        OUTPUT_DIR / "monitoring_result.json"
    ),
    timeout: int = 3,
    retries: int = 1,
    profile: str = "FULL",
) -> dict[str, Any]:
    with MonitoringRunLock():
        return _run_monitoring_once_unlocked(
            excel_file=excel_file,
            output_file=output_file,
            timeout=timeout,
            retries=retries,
            profile=profile,
        )


def print_monitoring_summary(
    summary: dict[str, Any],
) -> None:
    print("\n" + "=" * 50)
    print("MONITORING ÖZETİ")
    print("=" * 50)
    print(
        f"Toplam cihaz: "
        f"{summary['total_devices']}"
    )
    print(
        f"Erişilebilir: "
        f"{summary['reachable']}"
    )
    print(
        f"Erişilemeyen: "
        f"{summary['unreachable']}"
    )
    print(
        f"Sonuç dosyası: "
        f"{summary['output_file']}"
    )
    print(
        f"Atlanan: "
        f"{summary['skipped']}"
    )
    print(
        f"Toplam Alarm: "
        f"{summary['total_alerts']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SNMP cihaz monitoring uygulaması"
    )

    parser.add_argument(
        "--excel",
        default=str(DEFAULT_EXCEL_FILE),
        help="Excel envanter dosyası",
    )

    parser.add_argument(
        "--output",
        default=str(
            OUTPUT_DIR / "monitoring_result.json"
        ),
        help="Monitoring çıktı dosyası",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=161,
        help="SNMP portu",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=3,
        help="SNMP timeout süresi",
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=1,
        help="SNMP tekrar sayısı",
    )


    args = parser.parse_args()

    summary = run_monitoring_once(
        excel_file=args.excel,
        output_file=args.output,
        timeout=args.timeout,
        retries=args.retries,
    )

    print_monitoring_summary(summary)

  

if __name__ == "__main__":
    main()
