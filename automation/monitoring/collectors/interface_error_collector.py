import time
from typing import Any

from automation.monitoring.config.oid_registry import (
    INTERFACE_OIDS,
)


class InterfaceErrorCollector:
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

    def _collect_counters(
        self,
    ) -> dict[int, dict[str, int | None]]:
        counter_names = [
            "in_errors",
            "out_errors",
            "in_discards",
            "out_discards",
        ]

        counters_by_name = {}

        for counter_name in counter_names:
            items = self.snmp_client.walk(
                INTERFACE_OIDS[counter_name]
            )

            counters_by_name[counter_name] = {
                item["index"]: self._to_int(
                    item["value"]
                )
                for item in items
                if item["index"] is not None
            }

        indexes = set()

        for values in counters_by_name.values():
            indexes.update(values.keys())

        result = {}

        for index in indexes:
            result[index] = {
                counter_name: counters_by_name[
                    counter_name
                ].get(index)
                for counter_name in counter_names
            }

        return result

    @staticmethod
    def _calculate_delta(
        first_value: int | None,
        second_value: int | None,
    ) -> int | None:
        if first_value is None or second_value is None:
            return None

        if second_value < first_value:
            # Sayaç sıfırlanmış veya taşmış olabilir.
            return None

        return second_value - first_value

    def collect(
        self,
    ) -> dict[int, dict[str, Any]]:
        first_sample = self._collect_counters()

        start_time = time.monotonic()
        time.sleep(self.interval_seconds)
        elapsed_seconds = time.monotonic() - start_time

        second_sample = self._collect_counters()

        results = {}

        indexes = (
            set(first_sample)
            | set(second_sample)
        )

        for index in indexes:
            first = first_sample.get(index, {})
            second = second_sample.get(index, {})

            in_errors_delta = self._calculate_delta(
                first.get("in_errors"),
                second.get("in_errors"),
            )

            out_errors_delta = self._calculate_delta(
                first.get("out_errors"),
                second.get("out_errors"),
            )

            in_discards_delta = self._calculate_delta(
                first.get("in_discards"),
                second.get("in_discards"),
            )

            out_discards_delta = self._calculate_delta(
                first.get("out_discards"),
                second.get("out_discards"),
            )

            delta_values = [
                in_errors_delta,
                out_errors_delta,
                in_discards_delta,
                out_discards_delta,
            ]

            total_delta = sum(
                value
                for value in delta_values
                if value is not None
            )

            results[index] = {
                "sample_interval_seconds": round(
                    elapsed_seconds,
                    3,
                ),
                "in_errors_total": second.get(
                    "in_errors"
                ),
                "out_errors_total": second.get(
                    "out_errors"
                ),
                "in_discards_total": second.get(
                    "in_discards"
                ),
                "out_discards_total": second.get(
                    "out_discards"
                ),
                "in_errors_delta": in_errors_delta,
                "out_errors_delta": out_errors_delta,
                "in_discards_delta": in_discards_delta,
                "out_discards_delta": out_discards_delta,
                "total_delta": total_delta,
                "new_errors_detected": total_delta > 0,
            }

        return results
