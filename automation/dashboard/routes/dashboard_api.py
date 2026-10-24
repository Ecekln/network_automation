from pathlib import Path

from fastapi import APIRouter

from automation.dashboard.services.json_service import (
    read_json_file,
)


router = APIRouter(
    prefix="/api/dashboard",
    tags=["dashboard"],
)


MONITORING_RESULT_FILE = Path(
    "automation/monitoring/output/"
    "monitoring_result.json"
)

ACTIVE_ALERTS_FILE = Path(
    "automation/monitoring/output/"
    "active_alerts.json"
)


@router.get("/summary")
def dashboard_summary():
    result = read_json_file(
        MONITORING_RESULT_FILE,
        {},
    )

    summary = result.get(
        "summary",
        {},
    )

    active_alerts = read_json_file(
        ACTIVE_ALERTS_FILE,
        {},
    )

    return {
        "total_devices": summary.get(
            "total_devices",
            0,
        ),
        "reachable": summary.get(
            "reachable",
            0,
        ),
        "unreachable": summary.get(
            "unreachable",
            0,
        ),
        "active_alerts": len(
            active_alerts
        ),
        "last_update": result.get(
            "timestamp"
        ),
    }
