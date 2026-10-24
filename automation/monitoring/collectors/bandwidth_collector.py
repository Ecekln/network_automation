import time
from typing import Any

from automation.monitoring.config.oid_registry import (
    INTERFACE_OIDS,
)


class BandwidthCollector:
    def __init__(
        self,
        snmp_client: Any,
        interval_seconds: float = 5.0,
    ) -> None:
        self.snmp_client = snmp_client
        self.interval_seconds = interval_seconds

    @staticmethod
    def _to_int(value: Any) -> int | None:
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return None

    def _collect_counters(self) -> dict[int, dict[str, int]]:
        in_octets = self.snmp_client.walk(
            INTERFACE_OIDS["hc_in_octets"]
        )

        out_octets = self.snmp_client.walk(
            INTERFACE_OIDS["hc_out_octets"]
        )

        speeds = self.snmp_client.walk(
            INTERFACE_OIDS["high_speed"]
        )

        in_by_index = {
            item["index"]: self._to_int(item["value"])
            for item in in_octets
            if item["index"] is not None
        }

        out_by_index = {
            item["index"]: self._to_int(item["value"])
            for item in out_octets
            if item["index"] is not None
        }

        speed_by_index = {
            item["index"]: self._to_int(item["value"])
            for item in speeds
            if item["index"] is not None
        }

        indexes = (
            set(in_by_index)
            | set(out_by_index)
            | set(speed_by_index)
        )

        counters = {}

        for index in indexes:
            counters[index] = {
                "in_octets": in_by_index.get(index),
                "out_octets": out_by_index.get(index),
                "capacity_mbps": speed_by_index.get(index),
            }

        return counters

    @staticmethod
    def _calculate_delta(
        first_value: int | None,
        second_value: int | None,
    ) -> int | None:
        if first_value is None or second_value is None:
            return None

        if second_value < first_value:
            # Sayaç resetlenmiş veya taşmış olabilir.
            return None

        return second_value - first_value

    def collect(self) -> dict[int, dict[str, Any]]:
        first_sample = self._collect_counters()

        start_time = time.monotonic()
        time.sleep(self.interval_seconds)
        elapsed_seconds = time.monotonic() - start_time

        second_sample = self._collect_counters()

        results: dict[int, dict[str, Any]] = {}

        all_indexes = (
            set(first_sample)
            | set(second_sample)
        )

        for index in all_indexes:
            first = first_sample.get(index, {})
            second = second_sample.get(index, {})

            in_delta = self._calculate_delta(
                first.get("in_octets"),
                second.get("in_octets"),
            )

            out_delta = self._calculate_delta(
                first.get("out_octets"),
                second.get("out_octets"),
            )

            in_bps = (
                (in_delta * 8) / elapsed_seconds
                if in_delta is not None
                else None
            )

            out_bps = (
                (out_delta * 8) / elapsed_seconds
                if out_delta is not None
                else None
            )

            capacity_mbps = (
                second.get("capacity_mbps")
                or first.get("capacity_mbps")
            )

            capacity_bps = (
                capacity_mbps * 1_000_000
                if isinstance(capacity_mbps, int)
                and capacity_mbps > 0
                else None
            )

            peak_bps = max(
                value
                for value in [in_bps, out_bps]
                if value is not None
            ) if any(
                value is not None
                for value in [in_bps, out_bps]
            ) else None

            utilization_percent = (
                (peak_bps / capacity_bps) * 100
                if peak_bps is not None
                and capacity_bps
                else None
            )

            results[index] = {
                "sample_interval_seconds": round(
                    elapsed_seconds,
                    3,
                ),
                "in_bps": (
                    round(in_bps, 2)
                    if in_bps is not None
                    else None
                ),
                "out_bps": (
                    round(out_bps, 2)
                    if out_bps is not None
                    else None
                ),
                "in_mbps": (
                    round(in_bps / 1_000_000, 4)
                    if in_bps is not None
                    else None
                ),
                "out_mbps": (
                    round(out_bps / 1_000_000, 4)
                    if out_bps is not None
                    else None
                ),
                "capacity_mbps": capacity_mbps,
                "utilization_percent": (
                    round(utilization_percent, 4)
                    if utilization_percent is not None
                    else None
                ),
            }

        return results
