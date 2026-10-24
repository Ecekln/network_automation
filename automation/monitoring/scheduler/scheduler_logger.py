import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from automation.utils.log_rotation import (
    rotate_log_file,
)


DEFAULT_SCHEDULER_LOG_FILE = Path(
    "automation/logs/scheduler.jsonl"
)


def write_scheduler_log(
    event: dict[str, Any],
    log_file: str | Path = DEFAULT_SCHEDULER_LOG_FILE,
) -> Path:
    log_path = Path(log_file)

    log_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        **event,
    }

    rotate_log_file(
        log_path,
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
    )

    with log_path.open(
        "a",
        encoding="utf-8",
    ) as file:
        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
            )
            + "\n"
        )

    return log_path
