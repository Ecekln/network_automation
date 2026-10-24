from typing import Any
import json
from pathlib import Path

DEFAULT_CPU_THRESHOLD = 80
DEFAULT_MEMORY_THRESHOLD = 90
DEFAULT_BANDWIDTH_THRESHOLD = 80
DEFAULT_INTERFACE_ERROR_THRESHOLD = 1
ALERT_POLICY_FILE = Path(
    "automation/monitoring/policies/alert_policy.json"
)


def load_alert_policy() -> dict:
    default_policy = {
        "cpu_threshold":
            DEFAULT_CPU_THRESHOLD,

        "memory_threshold":
            DEFAULT_MEMORY_THRESHOLD,

        "bandwidth_threshold":
            DEFAULT_BANDWIDTH_THRESHOLD,

        "interface_error_threshold":
            DEFAULT_INTERFACE_ERROR_THRESHOLD,

        "critical_interface_alerts_enabled":
            True,
    }

    if not ALERT_POLICY_FILE.exists():
        return default_policy

    try:
        with ALERT_POLICY_FILE.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return default_policy

        return {
            **default_policy,
            **data,
        }

    except (
        OSError,
        json.JSONDecodeError,
    ):
        return default_policy

def evaluate_alerts(
    result: dict[str, Any],
    cpu_threshold: int | None = None,
    memory_threshold: int | None = None,
    bandwidth_threshold: int | None = None,
    interface_error_threshold: int | None = None, 
) -> list[dict[str, Any]]:
    alerts: list[dict[str, Any]] = []

    policy = load_alert_policy()

    if cpu_threshold is None:
        cpu_threshold = int(
            policy["cpu_threshold"]
        )

    if memory_threshold is None:
        memory_threshold = int(
            policy["memory_threshold"]
        )

    if bandwidth_threshold is None:
        bandwidth_threshold = int(
            policy["bandwidth_threshold"]
        )

    if interface_error_threshold is None:
        interface_error_threshold = int(
            policy[
                "interface_error_threshold"
            ]
        )

    device = result.get("device", {})
    system = result.get("system", {})

    hostname = device.get("hostname")
    ip_address = device.get("ip_address")
    device_status = device.get("status")

    if device_status == "UNREACHABLE":
        error = result.get("error", {})

        alerts.append(
            {
                "type": "DEVICE_UNREACHABLE",
                "severity": "CRITICAL",
                "hostname": hostname,
                "ip_address": ip_address,
                "current_value": None,
                "threshold": None,
                "message": (
                    "Cihaza SNMP üzerinden ulaşılamıyor. "
                    f"Hata: {error.get('message', 'Bilinmeyen hata')}"
                ),
            }
        )

    interfaces = result.get("interfaces", [])

    for interface in interfaces:
        errors = interface.get("errors") or {}

        total_delta = errors.get("total_delta")

        if not isinstance(total_delta, (int, float)):
            continue

        if total_delta < interface_error_threshold:
            continue

        alerts.append(
            {
                "type": "INTERFACE_ERRORS_HIGH",
                "severity": "WARNING",
                "hostname": hostname,
                "ip_address": ip_address,
                "interface": interface.get("name"),
                "current_value": total_delta,
                "threshold": interface_error_threshold,
                "in_errors_delta": errors.get(
                    "in_errors_delta"
                ),
                "out_errors_delta": errors.get(
                    "out_errors_delta"
                ),
                "in_discards_delta": errors.get(
                    "in_discards_delta"
                ),
                "out_discards_delta": errors.get(
                    "out_discards_delta"
                ),
                "message": (
                    f"{interface.get('name')} interface üzerinde "
                    f"{total_delta} yeni hata veya discard oluştu."
                ),
            }
        )

        return alerts

    if device_status != "REACHABLE":
        return alerts

    cpu_percent = system.get("cpu_percent")

    if (
        isinstance(cpu_percent, (int, float))
        and cpu_percent >= cpu_threshold
    ):
        alerts.append(
            {
                "type": "HIGH_CPU",
                "severity": "WARNING",
                "hostname": hostname,
                "ip_address": ip_address,
                "current_value": cpu_percent,
                "threshold": cpu_threshold,
                "message": (
                    f"CPU kullanımı yüksek: "
                    f"%{cpu_percent}"
                ),
            }
        )

    memory = system.get("memory") or {}
    memory_percent = memory.get("usage_percent")

    if (
        isinstance(memory_percent, (int, float))
        and memory_percent >= memory_threshold
    ):
        alerts.append(
            {
                "type": "HIGH_MEMORY",
                "severity": "WARNING",
                "hostname": hostname,
                "ip_address": ip_address,
                "current_value": memory_percent,
                "threshold": memory_threshold,
                "message": (
                    f"Bellek kullanımı yüksek: "
                    f"%{memory_percent}"
                ),
            }
        )

    interfaces = result.get("interfaces", [])

    for interface in interfaces:
        interface_status = interface.get("status")

        if interface_status != "UP":
            continue

        bandwidth = interface.get("bandwidth") or {}

        utilization_percent = bandwidth.get(
            "utilization_percent"
        )

        capacity_mbps = bandwidth.get(
            "capacity_mbps"
        )

        if (
            not isinstance(
                utilization_percent,
                (int, float),
            )
            or not isinstance(
                capacity_mbps,
                (int, float),
            )
            or capacity_mbps <= 0
        ):
            continue

        if utilization_percent >= bandwidth_threshold:
            alerts.append(
                {
                    "type": "HIGH_BANDWIDTH",
                    "severity": "WARNING",
                    "hostname": hostname,
                    "ip_address": ip_address,
                    "interface": interface.get("name"),
                    "current_value": utilization_percent,
                    "threshold": bandwidth_threshold,
                    "in_mbps": bandwidth.get("in_mbps"),
                    "out_mbps": bandwidth.get("out_mbps"),
                    "capacity_mbps": capacity_mbps,
                    "message": (
                        f"{interface.get('name')} interface "
                        f"kullanımı yüksek: "
                        f"%{utilization_percent}"
                    ),
                }
            )

    return alerts
