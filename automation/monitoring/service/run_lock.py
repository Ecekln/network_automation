import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_LOCK_FILE = Path(
    "automation/monitoring/output/monitoring.lock"
)


class MonitoringAlreadyRunningError(RuntimeError):
    """Başka bir monitoring işlemi zaten çalışıyorsa oluşur."""


class MonitoringRunLock:
    def __init__(
        self,
        lock_file: str | Path = DEFAULT_LOCK_FILE,
    ) -> None:
        self.lock_path = Path(lock_file)
        self.acquired = False

    def acquire(self) -> None:
        self.lock_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        lock_data: dict[str, Any] = {
            "pid": os.getpid(),
            "started_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        try:
            file_descriptor = os.open(
                self.lock_path,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            )
        except FileExistsError as error:
            existing_lock = self._read_existing_lock()

            raise MonitoringAlreadyRunningError(
                "Monitoring işlemi zaten çalışıyor. "
                f"Lock bilgisi: {existing_lock}"
            ) from error

        try:
            with os.fdopen(
                file_descriptor,
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    lock_data,
                    file,
                    ensure_ascii=False,
                )
        except Exception:
            self.lock_path.unlink(
                missing_ok=True
            )
            raise

        self.acquired = True

    def release(self) -> None:
        if not self.acquired:
            return

        self.lock_path.unlink(
            missing_ok=True
        )

        self.acquired = False

    def _read_existing_lock(self) -> dict[str, Any]:
        try:
            with self.lock_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                return json.load(file)
        except (
            OSError,
            json.JSONDecodeError,
        ):
            return {
                "lock_file": str(self.lock_path),
                "message": (
                    "Lock dosyası mevcut ancak "
                    "içeriği okunamadı."
                ),
            }

    def __enter__(self) -> "MonitoringRunLock":
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_value: object,
        traceback: object,
    ) -> None:
        self.release()
