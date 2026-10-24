import json
from pathlib import Path
from typing import Any


DEFAULT_POLICY_FILE = Path(
    "automation/monitoring/policies/"
    "monitoring_policy.json"
)


SUPPORTED_COLLECTORS = {
    "reachability",
    "interface_status",
    "cpu",
    "memory",
    "bandwidth",
    "interface_errors",
}


class MonitoringPolicyError(ValueError):
    pass


def load_policy(
    policy_file: str | Path = DEFAULT_POLICY_FILE,
) -> dict[str, Any]:
    path = Path(policy_file)

    if not path.exists():
        raise MonitoringPolicyError(
            f"Monitoring policy dosyası bulunamadı: {path}"
        )

    try:
        with path.open(
            "r",
            encoding="utf-8",
        ) as file:
            policy = json.load(file)

    except json.JSONDecodeError as error:
        raise MonitoringPolicyError(
            f"Monitoring policy JSON formatı hatalı: {error}"
        ) from error

    validate_policy(policy)

    return policy


def validate_policy(
    policy: dict[str, Any],
) -> None:
    if not isinstance(policy, dict):
        raise MonitoringPolicyError(
            "Policy bir JSON object olmalıdır."
        )

    if not isinstance(
        policy.get("enabled"),
        bool,
    ):
        raise MonitoringPolicyError(
            "'enabled' alanı true veya false olmalıdır."
        )

    check_interval = policy.get(
        "scheduler_check_interval_seconds"
    )

    if (
        not isinstance(check_interval, int)
        or check_interval < 1
    ):
        raise MonitoringPolicyError(
            "scheduler_check_interval_seconds "
            "pozitif integer olmalıdır."
        )

    collectors = policy.get("collectors")

    if not isinstance(collectors, dict):
        raise MonitoringPolicyError(
            "'collectors' alanı object olmalıdır."
        )

    unknown_collectors = (
        set(collectors)
        - SUPPORTED_COLLECTORS
    )

    if unknown_collectors:
        raise MonitoringPolicyError(
            "Desteklenmeyen collector: "
            + ", ".join(
                sorted(unknown_collectors)
            )
        )

    for collector_name in SUPPORTED_COLLECTORS:
        if collector_name not in collectors:
            raise MonitoringPolicyError(
                f"Collector eksik: {collector_name}"
            )

        collector_policy = collectors[
            collector_name
        ]

        if not isinstance(
            collector_policy,
            dict,
        ):
            raise MonitoringPolicyError(
                f"{collector_name} ayarı "
                "object olmalıdır."
            )

        if not isinstance(
            collector_policy.get("enabled"),
            bool,
        ):
            raise MonitoringPolicyError(
                f"{collector_name}.enabled "
                "true veya false olmalıdır."
            )

        interval = collector_policy.get(
            "interval_seconds"
        )

        if (
            not isinstance(interval, int)
            or interval < 1
        ):
            raise MonitoringPolicyError(
                f"{collector_name}."
                "interval_seconds "
                "pozitif integer olmalıdır."
            )


def get_collector_policy(
    collector_name: str,
    policy_file: str | Path = DEFAULT_POLICY_FILE,
) -> dict[str, Any]:
    normalized_name = (
        collector_name
        .strip()
        .lower()
    )

    if normalized_name not in SUPPORTED_COLLECTORS:
        raise MonitoringPolicyError(
            f"Desteklenmeyen collector: "
            f"{collector_name}"
        )

    policy = load_policy(
        policy_file
    )

    return policy["collectors"][
        normalized_name
    ]
