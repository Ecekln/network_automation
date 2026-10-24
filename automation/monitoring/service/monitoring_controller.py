import threading
from datetime import datetime, timezone

from automation.monitoring.scheduler.policy_scheduler import (
    run_policy_scheduler,
)

class MonitoringController:
    def __init__(self) -> None:
        self._running = False
        self._thread = None

        self._interval_seconds = 60
        self._profile = "FULL"

        self._last_poll = None
        self._next_poll = None

        self._stop_event = threading.Event()

    @property
    def running(self) -> bool:
        return self._running

    def start(
        self,
        interval_seconds: int = 5,
        profile: str = "POLICY",
    ) -> dict:

        if self._running:
            return {
                "status": "ALREADY_RUNNING",
                "message": (
                    "Monitoring zaten çalışıyor."
                ),
            }

        self._interval_seconds = 5
        self._profile = "POLICY"

        self._stop_event.clear()

        self._running = True

        self._last_poll = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        self._next_poll = None

        self._thread = threading.Thread(
            target=self._run_loop,
            daemon=True,
        )

        self._thread.start()

        return {
            "status": "STARTED",
            "interval_seconds":
                self._interval_seconds,
            "profile":
                self._profile,
        }

    def stop(self) -> dict:

        if not self._running:

            self._next_poll = None

            return {
                "status": "ALREADY_STOPPED",
                "message": (
                    "Monitoring zaten durmuş."
                ),
            }

        self._stop_event.set()

        self._running = False
        self._next_poll = None

        return {
            "status": "STOPPED",
            "message": (
                "Monitoring durduruldu."
            ),
        }
    
    def status(self) -> dict:

        return {
            "running":
                self._running,

            "interval_seconds":
                self._interval_seconds,

            "profile":
                self._profile,

            "last_poll":
                self._last_poll,

            "next_poll":
                self._next_poll,
        }

    def _run_loop(self) -> None:

        try:

            self._last_poll = (
                datetime.now(
                    timezone.utc
                ).isoformat()
            )

            run_policy_scheduler(
                stop_event=self._stop_event,
                timeout=5,
                retries=2,
            )

        finally:

            self._running = False
            self._next_poll = None
            
monitoring_controller = (
    MonitoringController()
)