import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_ACTIVE_ALERTS_FILE = Path(
    "automation/monitoring/output/active_alerts.json"
)


def build_alert_id(
    alert: dict[str, Any],
) -> str:
    hostname = str(
        alert.get("hostname") or "UNKNOWN_DEVICE"
    )

    interface = str(
        alert.get("interface") or "DEVICE"
    )

    alert_type = str(
        alert.get("type") or "UNKNOWN_ALERT"
    )

    return (
        f"{hostname}:"
        f"{interface}:"
        f"{alert_type}"
    )


def load_active_alerts(
    state_file: str | Path = DEFAULT_ACTIVE_ALERTS_FILE,
) -> dict[str, dict[str, Any]]:
    path = Path(state_file)

    if not path.exists():
        return {}

    try:
        with path.open(
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return {}

        return data

    except (
        OSError,
        json.JSONDecodeError,
    ):
        return {}


def save_active_alerts(
    alerts: dict[str, dict[str, Any]],
    state_file: str | Path = DEFAULT_ACTIVE_ALERTS_FILE,
) -> Path:
    path = Path(state_file)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            alerts,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return path


def update_alert_states(
    current_alerts: list[dict[str, Any]],
    state_file: str | Path = DEFAULT_ACTIVE_ALERTS_FILE,
) -> dict[str, list[dict[str, Any]]]:
    now = datetime.now(
        timezone.utc
    ).isoformat()

    previous_alerts = load_active_alerts(
        state_file
    )

    current_by_id: dict[str, dict[str, Any]] = {}

    opened: list[dict[str, Any]] = []
    ongoing: list[dict[str, Any]] = []
    resolved: list[dict[str, Any]] = []

    current_alerts = [
        alert
        for alert in current_alerts
        if str(
            alert.get(
                "status",
                "",
            )
        ).upper() != "EVENT"
        and
        str(
            alert.get(
                "type",
                "",
            )
        ).upper()
        != "INTERFACE_STATUS_CHANGED"
        
    ]

    for alert in current_alerts:
        alert_id = build_alert_id(alert)

        previous = previous_alerts.get(
            alert_id
        )

        if previous is None:
            state = {
                **alert,
                "alert_id": alert_id,
                "status": "OPEN",
                "opened_at": now,
                "updated_at": now,
                "occurrence_count": 1,
            }

            opened.append(state)

        else:
            state = {
                **previous,
                **alert,
                "alert_id": alert_id,
                "status": "OPEN",
                "updated_at": now,
                "occurrence_count": int(
                    previous.get(
                        "occurrence_count",
                        1,
                    )
                ) + 1,
            }

            ongoing.append(state)

        current_by_id[alert_id] = state

    for alert_id, previous in previous_alerts.items():
        if alert_id in current_by_id:
            continue

        resolved_alert = {
            **previous,
            "status": "RESOLVED",
            "resolved_at": now,
            "updated_at": now,
        }

        resolved.append(
            resolved_alert
        )

    save_active_alerts(
        current_by_id,
        state_file,
    )

    return {
        "opened": opened,
        "ongoing": ongoing,
        "resolved": resolved,
        "active": list(
            current_by_id.values()
        ),
    }
