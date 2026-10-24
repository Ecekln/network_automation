import json
from pathlib import Path
from typing import Any


DEFAULT_RUN_LOG_FILE = Path(
    "automation/logs/monitoring_runs.jsonl"
)


def write_monitoring_run_log(
    run_result: dict[str, Any],
    log_file: str | Path = DEFAULT_RUN_LOG_FILE,
) -> Path:
    log_path = Path(log_file)

    log_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with log_path.open(
        "a",
        encoding="utf-8",
    ) as file:
        file.write(
            json.dumps(
                run_result,
                ensure_ascii=False,
            )
            + "\n"
        )

    return log_path
