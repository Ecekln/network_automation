import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ALERT_LOG_FILE = Path(
    "automation/logs/alerts.jsonl"
)


def write_alert_log(
    alert: dict[str, Any],
) -> None:
    ALERT_LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    log_record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        **alert,
    }

    with ALERT_LOG_FILE.open(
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
