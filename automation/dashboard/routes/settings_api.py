from fastapi import APIRouter
from pydantic import BaseModel

from automation.utils.excel_reader import (
    read_devices,
)

from automation.monitoring.policies.interface_alert_policy_manager import (
    get_device_interface_policy,
    update_device_interface_policy,
)
from automation.monitoring.snmp.snmp_client import (
    SNMPClient,
)

from automation.monitoring.collectors.interface_collector import (
    InterfaceCollector,
)


router = APIRouter(
    prefix="/api/settings",
    tags=["settings"],
)


class InterfacePolicyRequest(BaseModel):
    device_key: str
    interfaces: dict[str, str]


@router.get("/devices")
def get_settings_devices():

    devices = read_devices(
        "automation/devices/configurations.xlsx"
    )

    result = []

    for device in devices:

        result.append(
            {
                "hostname":
                    device.get("Hostname"),

                "ip_address":
                    device.get("IP_Address"),

                "vendor":
                    device.get("Vendor"),
            }
        )

    return {
        "devices": result,
    }


@router.get(
    "/interface-policy/{device_key}"
)
def get_interface_policy(
    device_key: str,
):

    return {
        "device_key":
            device_key,

        "interfaces":
            get_device_interface_policy(
                device_key
            ),
    }


@router.put("/interface-policy")
def save_interface_policy(
    request: InterfacePolicyRequest,
):

    policy = update_device_interface_policy(
            request.device_key,
            request.interfaces,
        )

    return {
        "status": "UPDATED",
        "device_key":
            request.device_key,
        "interfaces":
            policy.get(
                request.device_key,
                {},
            ),
    }

@router.get(
    "/interfaces/{device_key}"
)
def get_device_interfaces(
    device_key: str,
):

    devices = read_devices(
        "automation/devices/configurations.xlsx"
    )

    selected_device = None

    for device in devices:
        if str(
            device.get("Hostname", "")
        ).strip() == device_key:
            selected_device = device
            break

    if selected_device is None:
        return {
            "status": "NOT_FOUND",
            "device_key": device_key,
            "interfaces": [],
        }

    ip_address = str(
        selected_device.get(
            "IP_Address",
            ""
        )
    ).strip()

    vendor = str(
        selected_device.get(
            "Vendor",
            ""
        )
    ).strip()

    community = str(
        selected_device.get(
            "SNMP_Community",
            "public",
        )
    ).strip()

    snmp = SNMPClient(
        ip=ip_address,
        community=community,
        timeout=5,
        retries=2,
    )

    collector = InterfaceCollector(
        snmp_client=snmp,
        vendor=vendor,
    )

    interfaces = collector.collect()

    saved_policy = (
        get_device_interface_policy(
            device_key
        )
    )

    result = []

    for interface in interfaces:

        interface_name = str(
            interface.get(
                "name",
                ""
            )
        ).strip()

        severity = saved_policy.get(
            interface_name,
            "WARNING",
        )

        result.append(
            {
                "index":
                    interface.get("index"),

                "name":
                    interface_name,

                "status":
                    interface.get("status"),

                "severity":
                    severity,
            }
        )

    return {
        "status": "SUCCESS",

        "device": {
            "hostname":
                device_key,

            "ip_address":
                ip_address,

            "vendor":
                vendor,
        },

        "interfaces":
            result,
    }