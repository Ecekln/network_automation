import json
from pathlib import Path

from fastapi import APIRouter
from fastapi import APIRouter
from pydantic import BaseModel, Field

from automation.dashboard.services.json_service import (
    read_json_file,
)
from automation.monitoring.alerts.alert_manager import (
    ALERT_POLICY_FILE,
    load_alert_policy,
)


router = APIRouter(
    prefix="/api/alerts",
    tags=["alerts"],
)


ACTIVE_ALERTS_FILE = Path(
    "automation/monitoring/output/active_alerts.json"
)

ALERT_LOG_FILE = Path(
    "automation/logs/alerts.jsonl"
)

class AlertPolicyRequest(BaseModel):
    cpu_threshold: int = Field(
        ge=1,
        le=100,
    )

    memory_threshold: int = Field(
        ge=1,
        le=100,
    )

    bandwidth_threshold: int = Field(
        ge=1,
        le=100,
    )

    interface_error_threshold: int = Field(
        ge=1,
    )

    critical_interface_alerts_enabled: bool = True


@router.get("/active")
def get_active_alerts():

    active_alerts = read_json_file(
        ACTIVE_ALERTS_FILE,
        {},
    )

    alerts = list(
        active_alerts.values()
    )

    critical = sum(
        1
        for alert in alerts
        if str(
            alert.get("severity", "")
        ).upper() == "CRITICAL"
    )

    warning = sum(
        1
        for alert in alerts
        if str(
            alert.get("severity", "")
        ).upper() == "WARNING"
    )

    return {
        "total": len(alerts),
        "critical": critical,
        "warning": warning,
        "alerts": alerts,
    }


@router.get("/history")
def get_alert_history(
    limit: int = 100,
):

    if not ALERT_LOG_FILE.exists():
        return {
            "alerts": [],
        }

    alerts = []

    with ALERT_LOG_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            line = line.strip()

            if not line:
                continue

            try:
                alerts.append(
                    json.loads(line)
                )

            except json.JSONDecodeError:
                continue

    alerts = alerts[-limit:]
    alerts.reverse()

    resolved = sum(
        1
        for alert in alerts
        if str(
            alert.get("status", "")
        ).upper() == "RESOLVED"
    )

    return {
        "total": len(alerts),
        "resolved": resolved,
        "alerts": alerts,
    }

@router.get("/policy")
def get_alert_policy():

    return load_alert_policy()


@router.put("/policy")
def update_alert_policy(
    request: AlertPolicyRequest,
):

    policy = request.model_dump()

    ALERT_POLICY_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with ALERT_POLICY_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            policy,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return {
        "status": "UPDATED",
        "policy": policy,
    }