import json
import os
from datetime import datetime


OUTPUT_FILE = os.path.join(
    "automation",
    "output",
    "deployment_result.json",
)

def write_deployment_result(
    device: dict,
    deployment_status: str,
    verification_status: str,
    backup_file: str,
    commands: list[str],
    rollback_required: bool,
    rollback_status: str,
    rollback_message: str,
    pre_state: dict,
    post_state: dict,
    rollback_plan: dict,
    rollback_commands: list[str],
    rollback_execution: dict,
) -> None:
    result = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "device_name": device.get("Hostname"),
        "vendor": device.get("Vendor"),
        "ip_address": device.get("IP_Address"),
        "operation": "DEPLOY",
        "deployment_status": deployment_status,
        "verification_status": verification_status,
        "backup_status": "SUCCESS",
        "commands_sent": len(commands),
        "backup_file": backup_file,
        "commands": commands,
        "rollback_required": rollback_required,
        "rollback_status": rollback_status,
        "rollback_message": rollback_message,
        "pre_state": pre_state,
        "post_state": post_state,
        "rollback_plan": rollback_plan,
        "rollback_commands": rollback_commands,
        "rollback_execution": rollback_execution,
    }

    os.makedirs(
        os.path.dirname(OUTPUT_FILE),
        exist_ok=True,
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False,
        )