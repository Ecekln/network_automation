from copy import deepcopy
from datetime import datetime, timezone
from threading import Lock
from typing import Any
import json
from pathlib import Path
from automation.monitoring.alerts.alert_manager import (
    evaluate_alerts,
)

from automation.monitoring.alerts.critical_interface_alert import (
    evaluate_interface_down_alerts,
)


_STATE_LOCK = Lock()
_FILE_LOCK = Lock()

_DEVICE_STATES: dict[
    str,
    dict[str, Any],
] = {}


def _create_empty_device_state(
    hostname: str,
    ip_address: str,
    vendor: str,
) -> dict[str, Any]:

    return {
        "timestamp":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "device": {
            "hostname": hostname,
            "ip_address": ip_address,
            "vendor": vendor.lower(),
            "status": "UNKNOWN",
        },

        "system": {
            "model": None,
            "os_version": None,
            "serial_number": None,
            "description": None,
            "uptime_ticks": None,
            "uptime": None,
            "cpu_percent": None,
            "memory": None,
        },

        "interface_summary": {
            "total": 0,
            "up": 0,
            "down": 0,
            "other": 0,
        },

        "interfaces": [],

        "alerts": [],
    }


def _get_or_create_state(
    hostname: str,
    ip_address: str,
    vendor: str,
) -> dict[str, Any]:

    state = _DEVICE_STATES.get(
        ip_address
    )

    if state is None:

        state = _create_empty_device_state(
            hostname=hostname,
            ip_address=ip_address,
            vendor=vendor,
        )

        _DEVICE_STATES[
            ip_address
        ] = state

    return state


def update_device_state(
    hostname: str,
    ip_address: str,
    vendor: str,
    collector_result: dict[str, Any],
) -> dict[str, Any]:

    collector_name = str(
        collector_result.get(
            "collector",
            "",
        )
    ).strip().lower()

    collector_status = str(
        collector_result.get(
            "status",
            "",
        )
    ).strip().upper()

    collector_data = (
        collector_result.get(
            "data"
        )
    )

    with _STATE_LOCK:

        state = _get_or_create_state(
            hostname=hostname,
            ip_address=ip_address,
            vendor=vendor,
        )

        state["timestamp"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        state["device"][
            "hostname"
        ] = hostname

        state["device"][
            "ip_address"
        ] = ip_address

        state["device"][
            "vendor"
        ] = vendor.lower()

        if collector_status != "SUCCESS":
            return deepcopy(
                state
            )

        if collector_name == "reachability":

            reachable = bool(
                collector_data.get(
                    "reachable",
                    False,
                )
            )

            state["device"][
                "status"
            ] = (
                "REACHABLE"
                if reachable
                else "UNREACHABLE"
            )

            reported_hostname = (
                collector_data.get(
                    "hostname"
                )
            )

            if reported_hostname:
                state["device"][
                    "hostname"
                ] = reported_hostname


        elif collector_name == "cpu":

            state["system"][
                "cpu_percent"
            ] = collector_data


        elif collector_name == "memory":

            state["system"][
                "memory"
            ] = collector_data


        elif collector_name == "interface_status":

            interfaces = (
                collector_data.get(
                    "interfaces",
                    []
                )
            )

            existing_by_index = {
                interface.get(
                    "index"
                ): interface

                for interface
                in state[
                    "interfaces"
                ]

                if interface.get(
                    "index"
                ) is not None
            }

            merged_interfaces = []

            for interface in interfaces:

                index = interface.get(
                    "index"
                )

                existing = (
                    existing_by_index.get(
                        index,
                        {},
                    )
                )

                old_status = (
                    existing.get("status")
                )

                new_status = (
                    interface.get("status")
                )


                merged = {
                    **existing,
                    **interface,
                }


                if (
                    old_status is not None
                    and new_status is not None
                    and old_status != new_status
                ):

                    merged[
                        "status_changed"
                    ] = True

                    merged[
                        "previous_status"
                    ] = old_status

                    print(
                        f"INTERFACE CHANGE: "
                        f"{merged.get('name')} | "
                        f"{old_status} -> "
                        f"{new_status}"
                    )

                else:

                    merged[
                        "status_changed"
                    ] = False

                    merged.pop(
                        "previous_status",
                        None,
                    )


                merged_interfaces.append(
                    merged
                )

            state[
                "interfaces"
            ] = merged_interfaces

            total = int(
                collector_data.get(
                    "total",
                    len(
                        merged_interfaces
                    ),
                )
            )

            up = int(
                collector_data.get(
                    "up",
                    0,
                )
            )

            down = int(
                collector_data.get(
                    "down",
                    0,
                )
            )

            state[
                "interface_summary"
            ] = {
                "total": total,
                "up": up,
                "down": down,
                "other":
                    total
                    - up
                    - down,
            }


        elif collector_name == "bandwidth":

            bandwidth_by_index = (
                collector_data
                if isinstance(
                    collector_data,
                    dict,
                )
                else {}
            )

            for interface in state[
                "interfaces"
            ]:

                index = interface.get(
                    "index"
                )

                if index in bandwidth_by_index:

                    interface[
                        "bandwidth"
                    ] = (
                        bandwidth_by_index[
                            index
                        ]
                    )


        elif collector_name == "interface_errors":

            errors_by_index = (
                collector_data
                if isinstance(
                    collector_data,
                    dict,
                )
                else {}
            )

            for interface in state[
                "interfaces"
            ]:

                index = interface.get(
                    "index"
                )

                if index in errors_by_index:

                    interface[
                        "errors"
                    ] = (
                        errors_by_index[
                            index
                        ]
                    )

        alerts = evaluate_alerts(
            state
        )

        alerts.extend(
            evaluate_interface_down_alerts(
                state
            )
        )

        state["alerts"] = alerts

        return deepcopy(
            state
        )


def get_device_state(
    ip_address: str,
) -> dict[str, Any] | None:

    with _STATE_LOCK:

        state = _DEVICE_STATES.get(
            ip_address
        )

        if state is None:
            return None

        return deepcopy(
            state
        )


def get_all_device_states() -> list[
    dict[str, Any]
]:

    with _STATE_LOCK:

        return [
            deepcopy(
                state
            )
            for state
            in _DEVICE_STATES.values()
        ]


def clear_device_states() -> None:

    with _STATE_LOCK:
        _DEVICE_STATES.clear()


def build_monitoring_result() -> dict[str, Any]:

    devices = get_all_device_states()

    reachable_count = sum(
        1
        for device in devices
        if device.get(
            "device",
            {},
        ).get("status") == "REACHABLE"
    )

    unreachable_count = sum(
        1
        for device in devices
        if device.get(
            "device",
            {},
        ).get("status") == "UNREACHABLE"
    )

    skipped_count = sum(
        1
        for device in devices
        if device.get(
            "device",
            {},
        ).get("status") == "SKIPPED"
    )

    total_alerts = sum(
        len(
            device.get(
                "alerts",
                [],
            )
        )
        for device in devices
    )

    return {
        "timestamp":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "summary": {
            "total_devices":
                len(devices),

            "reachable":
                reachable_count,

            "unreachable":
                unreachable_count,

            "skipped":
                skipped_count,

            "total_alerts":
                total_alerts,
        },

        "devices":
            devices,
    }


def save_monitoring_state(
    output_file: str | Path,
) -> Path:

    output_path = Path(
        output_file
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    monitoring_result = (
        build_monitoring_result()
    )

    with _FILE_LOCK:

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