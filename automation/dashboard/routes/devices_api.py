import json
from pathlib import Path

from fastapi import APIRouter

from automation.dashboard.services.json_service import (
    read_json_file,
)


router = APIRouter(
    prefix="/api/devices",
    tags=["devices"],
)


MONITORING_RESULT_FILE = Path(
    "automation/monitoring/output/"
    "monitoring_result.json"
)

MONITORING_LOG_FILE = Path(
    "automation/logs/monitoring.jsonl"
)


@router.get("")
def get_devices():
    result = read_json_file(
        MONITORING_RESULT_FILE,
        {},
    )

    return {
        "devices": result.get(
            "devices",
            [],
        ),
    }

@router.get("/{hostname}")
def get_device(hostname: str):
    result = read_json_file(
        MONITORING_RESULT_FILE,
        {},
    )

    devices = result.get(
        "devices",
        [],
    )

    for item in devices:
        device = item.get(
            "device",
            {},
        )

        if (
            str(
                device.get(
                    "hostname",
                    ""
                )
            ).lower()
            ==
            hostname.lower()
        ):
            return item

    return {
        "error": "Device not found",
        "hostname": hostname,
    }

@router.get("/{hostname}/history")
def get_device_history(
    hostname: str,
    limit: int = 100,
):
    history = []

    if not MONITORING_LOG_FILE.exists():
        return {
            "hostname": hostname,
            "history": [],
        }

    with MONITORING_LOG_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:
        for line in file:
            line = line.strip()

            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue

            device = record.get(
                "device",
                {},
            )

            if (
                str(
                    device.get(
                        "hostname",
                        ""
                    )
                ).lower()
                !=
                hostname.lower()
            ):
                continue

            system = record.get(
                "system"
            ) or {}

            memory = system.get(
                "memory"
            ) or {}

            history.append(
                {
                    "timestamp": record.get(
                        "timestamp"
                    ),
                    "cpu_percent": system.get(
                        "cpu_percent"
                    ),
                    "memory_percent": memory.get(
                        "usage_percent"
                    ),
                }
            )

    return {
        "hostname": hostname,
        "history": history[-limit:],
    }