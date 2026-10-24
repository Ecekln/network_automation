from pathlib import Path


def rotate_log_file(
    log_file: str | Path,
    max_bytes: int = 10 * 1024 * 1024,
    backup_count: int = 5,
) -> None:
    log_path = Path(log_file)

    if not log_path.exists():
        return

    if log_path.stat().st_size < max_bytes:
        return

    if backup_count < 1:
        log_path.unlink(missing_ok=True)
        return

    oldest_backup = Path(
        f"{log_path}.{backup_count}"
    )
    oldest_backup.unlink(missing_ok=True)

    for index in range(
        backup_count - 1,
        0,
        -1,
    ):
        source = Path(f"{log_path}.{index}")
        destination = Path(
            f"{log_path}.{index + 1}"
        )

        if source.exists():
            source.replace(destination)

    log_path.replace(
        Path(f"{log_path}.1")
    )
