import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LOG_FILE = Path(
    "automation/logs/monitoring.jsonl"
)


def write_monitoring_log(
    result: dict[str, Any],
) -> None:
    LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    log_record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "device": result.get(
            "device",
            {},
        ),
        "system": result.get(
            "system",
        ),
        "interface_summary": result.get(
            "interface_summary",
        ),
        "error": result.get(
            "error",
        ),
    }

    with LOG_FILE.open(
        "a",
        encoding="utf-8",
    ) as file:
        file.write(
            json.dumps(
                log_record,
                ensure_ascii=False,
            )
            + "\n"
        )
