import json
from datetime import datetime
from pathlib import Path


AUTOMATION_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = AUTOMATION_DIR / "logs"
LOG_FILE = LOG_DIR / "deployments.jsonl"


def write_deploy_log(
    device: dict,
    operation: str,
    status: str,
    message: str = "",
    commands: list[str] | None = None,
) -> None:
    """
    Deploy ve dry-run işlemlerini JSON Lines formatında kaydeder.
    Her satır ayrı bir JSON kaydıdır.
    """

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "device_name": device.get("Hostname"),
        "ip_address": device.get("IP_Address"),
        "vendor": device.get("Vendor"),
        "operation": operation,
        "status": status,
        "message": message,
        "commands": commands or [],
    }

    with LOG_FILE.open("a", encoding="utf-8") as log_file:
        log_file.write(
            json.dumps(log_record, ensure_ascii=False) + "\n"
        ) 