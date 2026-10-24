import json
from pathlib import Path
from typing import Any


INTERFACE_ALERT_POLICY_FILE = Path(
    "automation/monitoring/policies/"
    "interface_alert_policy.json"
)


VALID_SEVERITIES = {
    "CRITICAL",
    "WARNING",
    "DISABLED",
}


def load_interface_alert_policy() -> dict[str, Any]:

    if not INTERFACE_ALERT_POLICY_FILE.exists():
        return {}

    try:
        with INTERFACE_ALERT_POLICY_FILE.open(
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


def save_interface_alert_policy(
    policy: dict[str, Any],
) -> Path:

    INTERFACE_ALERT_POLICY_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with INTERFACE_ALERT_POLICY_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            policy,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return INTERFACE_ALERT_POLICY_FILE


def get_device_interface_policy(
    device_key: str,
) -> dict[str, str]:

    policy = load_interface_alert_policy()

    device_policy = policy.get(
            device_key,
            {},
        )

    if not isinstance(
        device_policy,
        dict,
    ):
        return {}

    return {
        str(interface_name):
            str(severity).upper()

        for (
            interface_name,
            severity
        )
        in device_policy.items()

        if str(severity).upper()
        in VALID_SEVERITIES
    }


def update_device_interface_policy(
    device_key: str,
    interfaces: dict[str, str],
) -> dict[str, Any]:

    policy = load_interface_alert_policy()

    normalized_interfaces = {}

    for (
        interface_name,
        severity
    ) in interfaces.items():

        normalized_severity = str(
                severity
            ).strip().upper()

        if (
            normalized_severity
            not in VALID_SEVERITIES
        ):
            raise ValueError(
                f"Geçersiz severity: "
                f"{severity}"
            )

        normalized_interfaces[
            str(interface_name).strip()
        ] = normalized_severity

    policy[
        str(device_key).strip()
    ] = normalized_interfaces

    save_interface_alert_policy(
        policy
    )

    return policy