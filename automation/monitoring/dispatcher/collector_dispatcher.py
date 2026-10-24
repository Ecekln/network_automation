from typing import Any

from automation.monitoring.snmp.snmp_client import (
    SNMPClient,
)
from automation.monitoring.collectors.system_collector import (
    SystemCollector,
)
from automation.monitoring.collectors.interface_collector import (
    InterfaceCollector,
)
from automation.monitoring.collectors.bandwidth_collector import (
    BandwidthCollector,
)
from automation.monitoring.collectors.interface_error_collector import (
    InterfaceErrorCollector,
)


SUPPORTED_JOBS = {
    "reachability",
    "interface_status",
    "cpu",
    "memory",
    "bandwidth",
    "interface_errors",
}


class CollectorDispatcherError(RuntimeError):
    pass


def dispatch_collector(
    collector_name: str,
    ip: str,
    vendor: str,
    community: str,
    port: int = 161,
    timeout: int = 3,
    retries: int = 1,
) -> dict[str, Any]:
    normalized_name = (
        collector_name
        .strip()
        .lower()
    )

    if normalized_name not in SUPPORTED_JOBS:
        raise CollectorDispatcherError(
            f"Desteklenmeyen collector: "
            f"{collector_name}"
        )

    snmp = SNMPClient(
        ip=ip,
        community=community,
        port=port,
        timeout=timeout,
        retries=retries,
    )

    if normalized_name == "reachability":
        collector = SystemCollector(
            snmp=snmp,
            vendor=vendor,
        )

        system_data = collector.collect()

        return {
            "collector": "reachability",
            "status": "SUCCESS",
            "data": {
                "hostname": system_data[
                    "hostname"
                ],
                "reachable": True,
            },
        }

    if normalized_name == "interface_status":
        collector = InterfaceCollector(
            snmp_client=snmp,
            vendor=vendor,
        )

        interfaces = collector.collect()

        up_count = sum(
            1
            for interface in interfaces
            if interface.get("status") == "UP"
        )

        down_count = sum(
            1
            for interface in interfaces
            if interface.get("status") == "DOWN"
        )

        return {
            "collector": "interface_status",
            "status": "SUCCESS",
            "data": {
                "total": len(interfaces),
                "up": up_count,
                "down": down_count,
                "interfaces": interfaces,
            },
        }

    if normalized_name in {
        "cpu",
        "memory",
    }:
        collector = SystemCollector(
            snmp=snmp,
            vendor=vendor,
        )

        system_data = collector.collect()

        if normalized_name == "cpu":
            value = system_data.get(
                "cpu_percent"
            )
        else:
            value = system_data.get(
                "memory"
            )

        return {
            "collector": normalized_name,
            "status": "SUCCESS",
            "data": value,
        }

    if normalized_name == "bandwidth":
        collector = BandwidthCollector(
            snmp_client=snmp,
            interval_seconds=5.0,
        )

        bandwidth = collector.collect()

        return {
            "collector": "bandwidth",
            "status": "SUCCESS",
            "data": bandwidth,
        }

    if normalized_name == "interface_errors":
        collector = InterfaceErrorCollector(
            snmp_client=snmp,
            interval_seconds=5.0,
        )

        errors = collector.collect()

        return {
            "collector": "interface_errors",
            "status": "SUCCESS",
            "data": errors,
        }

    raise CollectorDispatcherError(
        f"Collector çalıştırılamadı: "
        f"{collector_name}"
    )
