import ipaddress
import math
import re
from typing import Any


SUPPORTED_VENDORS = {
    "cisco",
    "huawei",
    "fortigate",
}

SAFE_HOSTNAME_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]{1,64}$"
)

SAFE_NAME_PATTERN = re.compile(
    r"^[A-Za-z0-9_. -]{1,64}$"
)


class InputValidationError(ValueError):
    """Cihaz envanteri doğrulama hatası."""


def is_empty(value: Any) -> bool:
    if value is None:
        return True

    if isinstance(value, float) and math.isnan(value):
        return True

    return not str(value).strip()


def validate_ip_address(value: Any) -> str:
    if is_empty(value):
        raise InputValidationError(
            "IP_Address bilgisi boş olamaz."
        )

    ip_address = str(value).strip()

    try:
        ipaddress.ip_address(ip_address)
    except ValueError as error:
        raise InputValidationError(
            f"Geçersiz IP adresi: {ip_address}"
        ) from error

    return ip_address


def validate_vendor(value: Any) -> str:
    if is_empty(value):
        raise InputValidationError(
            "Vendor bilgisi boş olamaz."
        )

    vendor = str(value).strip().lower()

    if vendor not in SUPPORTED_VENDORS:
        raise InputValidationError(
            f"Desteklenmeyen vendor: {value}"
        )

    return vendor


def validate_hostname(value: Any) -> str:
    if is_empty(value):
        raise InputValidationError(
            "Hostname bilgisi boş olamaz."
        )

    hostname = str(value).strip()

    if not SAFE_HOSTNAME_PATTERN.fullmatch(hostname):
        raise InputValidationError(
            "Hostname yalnızca harf, rakam, nokta, "
            "alt çizgi ve tire içerebilir."
        )

    return hostname


def validate_vlan_id(value: Any) -> int:
    if is_empty(value):
        raise InputValidationError(
            "VLAN_ID bilgisi boş olamaz."
        )

    try:
        vlan_id = int(value)
    except (TypeError, ValueError) as error:
        raise InputValidationError(
            f"VLAN_ID sayı olmalıdır: {value}"
        ) from error

    if not 1 <= vlan_id <= 4094:
        raise InputValidationError(
            f"VLAN_ID 1-4094 arasında olmalıdır: {vlan_id}"
        )

    return vlan_id


def validate_safe_text(
    value: Any,
    field_name: str,
    required: bool = False,
) -> str:
    if is_empty(value):
        if required:
            raise InputValidationError(
                f"{field_name} bilgisi boş olamaz."
            )

        return ""

    text = str(value).strip()

    if "\n" in text or "\r" in text:
        raise InputValidationError(
            f"{field_name} satır sonu içeremez."
        )

    if not SAFE_NAME_PATTERN.fullmatch(text):
        raise InputValidationError(
            f"{field_name} geçersiz karakter içeriyor."
        )

    return text


def validate_boolean(
    value: Any,
    field_name: str,
) -> bool:
    if isinstance(value, bool):
        return value

    normalized_value = str(value).strip().lower()

    if normalized_value in {
        "true",
        "1",
        "yes",
    }:
        return True

    if normalized_value in {
        "false",
        "0",
        "no",
    }:
        return False

    raise InputValidationError(
        f"{field_name} yalnızca TRUE/FALSE olmalıdır."
    )


def validate_device(device: dict) -> dict:
    hostname = validate_hostname(
        device.get("Hostname")
    )

    validate_ip_address(
        device.get("IP_Address")
    )

    validate_vendor(
        device.get("Vendor")
    )

    validate_vlan_id(
        device.get("VLAN_ID")
    )

    validate_safe_text(
        device.get("VLAN_Name"),
        field_name="VLAN_Name",
        required=True,
    )

    validate_safe_text(
        device.get("Username"),
        field_name="Username",
        required=True,
    )

    validate_boolean(
        device.get("Apply_Hostname", False),
        field_name="Apply_Hostname",
    )

    validate_boolean(
        device.get("SSH_Enable", False),
        field_name="SSH_Enable",
    )

    validate_boolean(
        device.get("SNMP_Enable", False),
        field_name="SNMP_Enable",
    )

    validate_boolean(
        device.get("Syslog_Enable", False),
        field_name="Syslog_Enable",
    )

    return device


def validate_devices(
    devices: list[dict],
) -> list[dict]:
    errors = []

    for row_number, device in enumerate(
        devices,
        start=2,
    ):
        try:
            validate_device(device)
        except InputValidationError as error:
            hostname = device.get(
                "Hostname",
                "Bilinmeyen cihaz",
            )

            errors.append(
                f"Excel satırı {row_number} "
                f"({hostname}): {error}"
            )

    if errors:
        error_message = "\n".join(
            f"- {error}"
            for error in errors
        )

        raise InputValidationError(
            "Envanter doğrulaması başarısız:\n"
            f"{error_message}"
        )

    return devices

SUPPORTED_OPERATIONS = {
    "create_vlan",
    "change_hostname",
    "enable_ssh",
    "configure_snmp",
    "configure_syslog",
}


def validate_operation(value: Any) -> str:
    if is_empty(value):
        raise InputValidationError(
            "Operation bilgisi boş olamaz."
        )

    operation = (
        str(value)
        .strip()
        .lower()
    )

    if operation not in SUPPORTED_OPERATIONS:
        raise InputValidationError(
            f"Desteklenmeyen operation: {value}"
        )

    return operation


def validate_automation_request(
    request: dict,
    vendor: str,
) -> dict:
    """
    Dashboard üzerinden gelen automation isteğini
    operation ve vendor bazında doğrular.
    """

    validated_vendor = validate_vendor(
        vendor
    )

    operation = validate_operation(
        request.get("operation")
    )

    validated = {
        "operation": operation,
    }


    # -------------------------------------------------
    # VLAN CREATE
    # -------------------------------------------------
    if operation == "create_vlan":

        validated["vlan_id"] = (
            validate_vlan_id(
                request.get("vlan_id")
            )
        )

        validated["vlan_name"] = (
            validate_safe_text(
                request.get("vlan_name"),
                field_name="VLAN_Name",
                required=False,
            )
        )


        # FortiGate VLAN oluştururken
        # parent interface bilinmek zorunda.
        if validated_vendor == "fortigate":

            validated["parent_interface"] = (
                validate_safe_text(
                    request.get(
                        "parent_interface"
                    ),
                    field_name="Parent_Interface",
                    required=True,
                )
            )

            validated["vdom"] = (
                validate_safe_text(
                    request.get("vdom"),
                    field_name="VDOM",
                    required=True,
                )
            )


    # -------------------------------------------------
    # HOSTNAME CHANGE
    # -------------------------------------------------
    elif operation == "change_hostname":

        validated["new_hostname"] = (
            validate_hostname(
                request.get(
                    "new_hostname"
                )
            )
        )


    # -------------------------------------------------
    # SSH ENABLE
    # -------------------------------------------------
    elif operation == "enable_ssh":

        if validated_vendor == "cisco":

            validated["domain_name"] = (
                validate_safe_text(
                    request.get(
                        "domain_name"
                    ),
                    field_name="Domain_Name",
                    required=False,
                )
            )

        if validated_vendor == "fortigate":

            validated["parent_interface"] = (
                validate_safe_text(
                    request.get(
                        "parent_interface"
                    ),
                    field_name="Parent_Interface",
                     required=True,
                )
            )


    # -------------------------------------------------
    # SNMP
    # -------------------------------------------------
    elif operation == "configure_snmp":

        validated["snmp_community"] = (
            validate_safe_text(
                request.get(
                    "snmp_community"
                ),
                field_name="SNMP_Community",
                required=True,
            )
        )


    # -------------------------------------------------
    # SYSLOG
    # -------------------------------------------------
    elif operation == "configure_syslog":

        syslog_server = (
            request.get(
                "syslog_server"
            )
        )

        validated["syslog_server"] = (
            validate_ip_address(
                syslog_server
            )
        )


    return validated
