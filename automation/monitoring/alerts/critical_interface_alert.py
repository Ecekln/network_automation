from typing import Any

from automation.monitoring.policies.interface_alert_policy_manager import (
    get_device_interface_policy,
)


def evaluate_interface_down_alerts(
    result: dict[str, Any],
) -> list[dict[str, Any]]:

    alerts: list[dict[str, Any]] = []

    device = result.get(
        "device",
        {},
    )

    if device.get("status") != "REACHABLE":
        return alerts

    hostname = str(
        device.get(
            "hostname",
            "",
        )
    ).strip()

    ip_address = device.get(
        "ip_address"
    )

    if not hostname:
        return alerts

    interface_policy = (
        get_device_interface_policy(
            hostname
        )
    )

    interfaces = result.get(
        "interfaces",
        [],
    )

    for interface in interfaces:

        interface_name = str(
            interface.get(
                "name",
                "",
            )
        ).strip()

        if not interface_name:
            continue

        status_changed = bool(
            interface.get(
                "status_changed",
                False,
            )
        )

        if not status_changed:
            continue

        previous_status = str(
            interface.get(
                "previous_status",
                "",
            )
        ).strip().upper()

        current_status = str(
            interface.get(
                "status",
                interface.get(
                    "oper_status",
                    "",
                ),
            )
        ).strip().upper()

        if (
            not previous_status
            or not current_status
        ):
            continue

        severity = str(
            interface_policy.get(
                interface_name,
                "WARNING",
            )
        ).strip().upper()

        if severity == "DISABLED":
            continue

        if severity not in {
            "WARNING",
            "CRITICAL",
        }:
            continue

        alerts.append(
            {
                "type":
                    "INTERFACE_STATUS_CHANGED",

                "severity":
                    severity,

                "hostname":
                    hostname,

                "ip_address":
                    ip_address,

                "interface":
                    interface_name,

                "previous_value":
                    previous_status,

                "current_value":
                    current_status,

                "threshold":
                    "STATUS_CHANGE",

                "message": (
                    f"Interface durumu değişti: "
                    f"{interface_name} "
                    f"{previous_status} -> "
                    f"{current_status}"
                ),
            }
        )

    return alerts