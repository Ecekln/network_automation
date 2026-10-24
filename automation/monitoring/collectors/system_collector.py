from automation.monitoring.config.oid_registry import SYSTEM_OIDS


class SystemCollector:

    def __init__(self, snmp, vendor):
        self.snmp = snmp
        self.vendor = vendor.lower()

        if self.vendor not in SYSTEM_OIDS:
            raise ValueError(
                f"Desteklenmeyen vendor: {vendor}"
            )

    def collect(self):
        common_oids = SYSTEM_OIDS["common"]
        vendor_oids = SYSTEM_OIDS[self.vendor]

        uptime_ticks = int(
            self.snmp.get(common_oids["uptime"])
        )

        hostname = self.snmp.get(
            common_oids["hostname"]
        )

        description = self.snmp.get(
        common_oids["description"]
        )

        if self.vendor == "cisco":
            resource_data = self._collect_cisco(
                vendor_oids
            )

        elif self.vendor == "huawei":
            resource_data = self._collect_huawei(
                vendor_oids
            )

        else:
            resource_data = {
                "cpu_percent": None,
                "memory": {
                    "used_bytes": None,
                    "free_bytes": None,
                    "total_bytes": None,
                    "usage_percent": None,
                },
            }

        return {
            "hostname": hostname,
            "vendor": self.vendor,

            "model": resource_data.get(
                "model"
            ),

            "serial_number": resource_data.get(
                "serial_number"
            ),

            "os_version": self.extract_os_version(
                description
            ),

            "description": description,

            "uptime_ticks": uptime_ticks,

            "uptime": self.format_uptime(
                uptime_ticks
            ),

            "cpu_percent": resource_data[
                "cpu_percent"
            ],

            "memory": resource_data[
                "memory"
            ],
        }

    def _collect_cisco(self, oids):

        model = self.snmp.get(
            oids["model"]
        ).strip()

        serial_number = self.snmp.get(
            oids["serial_number"]
        ).strip()

        cpu_values = self.snmp.walk(
            oids["cpu"]
        )

        memory_used_values = self.snmp.walk(
            oids["memory_used"]
        )

        memory_free_values = self.snmp.walk(
            oids["memory_free"]
        )

        cpu_percent = self._get_value_by_index(
            cpu_values,
            oids["cpu_index"],
        )

        memory_used = self._get_value_by_index(
            memory_used_values,
            oids["memory_index"],
        )

        memory_free = self._get_value_by_index(
            memory_free_values,
            oids["memory_index"],
        )

        memory_percent = (
            self._calculate_memory_percent(
                memory_used,
                memory_free,
            )
        )

        return {
            "model": model,
            "serial_number": serial_number,
            "cpu_percent": cpu_percent,
            "memory": {
                "used_bytes": memory_used,
                "free_bytes": memory_free,
                "total_bytes": (
                    memory_used + memory_free
                    if memory_used is not None
                    and memory_free is not None
                    else None
                ),
                "usage_percent": memory_percent,
            },
        }

    def _collect_huawei(self, oids):
        cpu_values = self.snmp.walk(
            oids["cpu"]
        )

        memory_values = self.snmp.walk(
            oids["memory_percent"]
        )

        resource_index = oids[
            "resource_index"
        ]

        cpu_percent = self._get_value_by_index(
            cpu_values,
            resource_index,
        )

        memory_percent = (
            self._get_value_by_index(
                memory_values,
                resource_index,
            )
        )

        return {
            "cpu_percent": cpu_percent,
            "memory": {
                "used_bytes": None,
                "free_bytes": None,
                "total_bytes": None,
                "usage_percent": memory_percent,
            },
        }

    @staticmethod
    def _get_value_by_index(values, index):
        for item in values:
            if item["index"] == index:
                try:
                    return int(item["value"])
                except (TypeError, ValueError):
                    return None

        return None

    @staticmethod
    def _calculate_memory_percent(
        used,
        free,
    ):
        if used is None or free is None:
            return None

        total = used + free

        if total == 0:
            return None

        return round(
            used / total * 100,
            2,
        )

    @staticmethod
    def extract_os_version(
        description: str,
    ) -> str | None:
        import re

        match = re.search(
            r"Version\s+([0-9A-Za-z.\-()]+)",
            description,
            re.IGNORECASE,
        )

        if not match:
            return None

        return match.group(1)

    @staticmethod
    def format_uptime(ticks):
        total_seconds = ticks // 100

        days, remaining = divmod(
            total_seconds,
            86400,
        )

        hours, remaining = divmod(
            remaining,
            3600,
        )

        minutes, seconds = divmod(
            remaining,
            60,
        )

        return (
            f"{days} gün "
            f"{hours} saat "
            f"{minutes} dakika "
            f"{seconds} saniye"
        )
