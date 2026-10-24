import json
from pathlib import Path
from typing import Any


def read_json_file(
    path: str | Path,
    default: Any,
) -> Any:
    file_path = Path(path)

    if not file_path.exists():
        return default

    try:
        with file_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            return json.load(file)

    except (
        json.JSONDecodeError,
        OSError,
    ):
        return default
