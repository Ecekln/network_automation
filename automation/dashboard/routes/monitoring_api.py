import json
from pathlib import Path
from fastapi import APIRouter
from automation.dashboard.services.json_service import (
 read_json_file,
)
from pydantic import BaseModel
from automation.monitoring.service.monitoring_controller import (
    monitoring_controller,
)
from automation.monitoring.policies.policy_manager import (
    DEFAULT_POLICY_FILE,
    load_policy,
)


router = APIRouter(
    prefix="/api/monitoring",
    tags=["monitoring"],
)

class MonitoringStartRequest(BaseModel):
    interval_seconds: int = 60
    profile: str = "FULL"

MONITORING_RESULT_FILE = Path(
    "automation/monitoring/output/"
    "monitoring_result.json"
)


MONITORING_RUNS_FILE = Path(
    "automation/logs/"
    "monitoring_runs.jsonl"
)


@router.get("/policy")
def get_monitoring_policy():
    return load_policy(
        DEFAULT_POLICY_FILE
    )


@router.get("/status")
def get_monitoring_status():
    result = read_json_file(
        MONITORING_RESULT_FILE,
        {},
    )

    devices = result.get(
        "devices",
        [],
    )

    summary = result.get(
        "summary",
        {},
    )

    last_run = None

    if MONITORING_RUNS_FILE.exists():

        with MONITORING_RUNS_FILE.open(
            "r",
            encoding="utf-8",
        ) as file:

            for line in file:
                line = line.strip()

                if not line:
                    continue

                try:
                    last_run = json.loads(
                        line
                    )

                except json.JSONDecodeError:
                    continue

    profile = None

    for item in devices:
        item_profile = item.get(
            "profile"
        )

        if item_profile:
            profile = item_profile
            break

    return {
        "status": (
            "ACTIVE"
            if devices
            else "NO DATA"
        ),

        "timestamp": result.get(
            "timestamp"
        ),

        "profile": profile,

        "summary": summary,

        "devices": devices,

        "last_run": last_run,
    }

@router.get("/runs")
def get_monitoring_runs(
    limit: int = 10,
):
    if not MONITORING_RUNS_FILE.exists():
        return {
            "runs": [],
        }

    runs = []

    with MONITORING_RUNS_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:
            line = line.strip()

            if not line:
                continue

            try:
                runs.append(
                    json.loads(line)
                )

            except json.JSONDecodeError:
                continue

    runs = runs[-limit:]

    runs.reverse()

    return {
        "runs": runs,
    }

@router.post("/start")
def start_monitoring(
    request: MonitoringStartRequest,
):
    return monitoring_controller.start(
        interval_seconds=request.interval_seconds,
        profile=request.profile,
    )


@router.post("/stop")
def stop_monitoring():
    return monitoring_controller.stop()


@router.get("/service-status")
def get_monitoring_service_status():
    return monitoring_controller.status()