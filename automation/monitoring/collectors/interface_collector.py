from typing import Any
import re
from typing import Any
from automation.monitoring.config.oid_registry import INTERFACE_OIDS

OPER_STATUS_MAP = {
    "1": "UP",
    "2": "DOWN",
    "3": "TESTING",
    "4": "UNKNOWN",
    "5": "DORMANT",
    "6": "NOT_PRESENT",
    "7": "LOWER_LAYER_DOWN",
}

def is_physical_interface(
    name: str,
    vendor: str,
) -> bool:
    interface_name = str(
        name or ""
    ).strip()

    vendor_name = str(
        vendor or ""
    ).strip().lower()

    if not interface_name:
        return False

    if vendor_name == "cisco":
        patterns = [
            r"^GigabitEthernet\d+/\d+/\d+$",
            r"^FastEthernet\d+/\d+/\d+$",
            r"^TenGigabitEthernet\d+/\d+/\d+$",
            r"^TwentyFiveGigE\d+/\d+/\d+$",
            r"^FortyGigabitEthernet\d+/\d+/\d+$",
            r"^HundredGigE\d+/\d+/\d+$",

            r"^Gi\d+/\d+/\d+$",
            r"^Fa\d+/\d+/\d+$",
            r"^Te\d+/\d+/\d+$",
        ]

        return any(
            re.match(
                pattern,
                interface_name,
                re.IGNORECASE,
            )
            for pattern in patterns
        )

    if vendor_name == "huawei":
        patterns = [
            r"^GigabitEthernet\d+/\d+/\d+$",
            r"^XGigabitEthernet\d+/\d+/\d+$",
            r"^10GE\d+/\d+/\d+$",
            r"^25GE\d+/\d+/\d+$",
            r"^40GE\d+/\d+/\d+$",
            r"^100GE\d+/\d+/\d+$",
            r"^Ethernet\d+/\d+/\d+$",
        ]

        return any(
            re.match(
                pattern,
                interface_name,
                re.IGNORECASE,
            )
            for pattern in patterns
        )

    if vendor_name == "fortigate":
        return bool(
            re.match(
                r"^port\d+$",
                interface_name,
                re.IGNORECASE,
            )
        )

    return False


class InterfaceCollector:
    def __init__(
        self,
        snmp_client: Any,
        vendor: str,
    ) -> None:
        self.snmp_client = snmp_client
        self.vendor = str(
            vendor or ""
        ).strip().lower()

    def collect(self) -> list[dict[str, Any]]:
        interface_names = self.snmp_client.walk(
            INTERFACE_OIDS["name"]
        )

        interface_statuses = self.snmp_client.walk(
            INTERFACE_OIDS["oper_status"]
        )

        names_by_index = {
            item["index"]: item["value"]
            for item in interface_names
            if item["index"] is not None
        }

        statuses_by_index = {
            item["index"]: item["value"]
            for item in interface_statuses
            if item["index"] is not None
        }

        interfaces = []

        for index, name in names_by_index.items():
            if not is_physical_interface(
                name,
                self.vendor,
            ):
                continue
    
            raw_status = statuses_by_index.get(index)


            status = OPER_STATUS_MAP.get(
                raw_status,
                "UNKNOWN",
            )

            interfaces.append(
                {
                    "index": index,
                    "name": name,
                    "status": status,
                    "oper_status": status,
                    "oper_status_code": (
                        int(raw_status)
                        if raw_status and raw_status.isdigit()
                        else None
                     ),
                }
            )

        return sorted(
            interfaces,
            key=lambda interface: interface["index"],
        )