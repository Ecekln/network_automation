import time
from netmiko import ConnectHandler
from automation.devops.config.secret_manager import (
    get_device_credentials,
)

DEVICE_TYPES = {
    "cisco": "cisco_ios",
    "huawei": "huawei",
    "fortigate": "fortinet",
}

BACKUP_COMMANDS = {
    "cisco": "show running-config",
    "huawei": "display current-configuration",
    "fortigate": "show full-configuration",
}


def get_device_type(vendor: str) -> str:
    normalized_vendor = vendor.strip().lower()

    if normalized_vendor not in DEVICE_TYPES:
        raise ValueError(f"Desteklenmeyen vendor: {vendor}")

    return DEVICE_TYPES[normalized_vendor]


def build_connection_params(device: dict) -> dict:
    vendor = device.get("Vendor")
    ip_address = device.get("IP_Address")
    username, password = get_device_credentials(device)

    if not vendor:
        raise ValueError("Vendor bilgisi eksik.")

    if not ip_address:
        raise ValueError("IP_Address bilgisi eksik.")


    return {
        "device_type": get_device_type(vendor),
        "host": str(ip_address).strip(),
        "username": username,
        "password": password,
        "port": 22,
        "timeout": 20,
        "conn_timeout": 15,
        "banner_timeout": 30,
        "auth_timeout": 30,
    }


def check_connection(device: dict) -> str:
    hostname = device.get("Hostname", "Bilinmeyen cihaz")
    connection_params = build_connection_params(device)

    connection = None

    try:
        print(f"{hostname} cihazına bağlantı deneniyor...")

        connection = ConnectHandler(**connection_params)
        prompt = connection.find_prompt()

        return prompt

    finally:
        if connection:
            connection.disconnect()


def get_current_config(device: dict) -> str:
    vendor = device.get("Vendor", "").strip().lower()
    hostname = device.get("Hostname", "Bilinmeyen cihaz")

    if vendor not in BACKUP_COMMANDS:
        raise ValueError(f"Backup desteklenmeyen vendor: {vendor}")

    connection_params = build_connection_params(device)
    backup_command = BACKUP_COMMANDS[vendor]

    connection = None

    try:
        print(f"{hostname} mevcut konfigürasyonu alınıyor...")

        connection = ConnectHandler(**connection_params)

        config_output = connection.send_command(
            backup_command,
            read_timeout=120,
        )

        if not config_output.strip():
            raise RuntimeError(
                f"{hostname} cihazından boş konfigürasyon çıktısı döndü."
            )

        return config_output

    finally:
        if connection:
            connection.disconnect()

def deploy_fortigate_commands(
    connection,
    commands: list[str],
) -> str:

    outputs = []

    for command in commands:

        connection.write_channel(
            f"{command}\n"
        )

        time.sleep(0.5)

        output = connection.read_channel()

        outputs.append(
            output
        )

        normalized_output = (
            output.lower()
        )

        if (
            "are you sure you want to continue"
            in normalized_output
            or "(y/n)" in normalized_output
        ):

            connection.write_channel(
                "y\n"
            )

            time.sleep(1)

            confirm_output = (
                connection.read_channel()
            )

            outputs.append(
                confirm_output
            )

    return "\n".join(outputs)

def deploy_config(device: dict, commands: list[str]) -> str:
    connection_params = build_connection_params(device)
    vendor = device.get("Vendor", "").strip().lower()

    connection = None

    try:
        connection = ConnectHandler(**connection_params)

        if vendor == "fortigate":
            output = connection.send_config_set(
                commands,
                cmd_verify=False,
            )

        elif vendor == "cisco":

            hostname_change = any(
                str(command)
                .strip()
                .lower()
                .startswith("hostname ")
                for command in commands
            )

            output = connection.send_config_set(
                commands,
                cmd_verify=not hostname_change,
                read_timeout=120,
            )

        elif vendor == "huawei":

            hostname_change = any(
                str(command)
                .strip()
                .lower()
                .startswith("sysname ")
                for command in commands
            )

            output = connection.send_config_set(
                commands,
                cmd_verify=not hostname_change,
                read_timeout=120,
            )

        else:
            raise ValueError(
                f"Desteklenmeyen vendor: {vendor}"
            )
       
        error_patterns = [
            "Command fail",
            "Return code",
            "Invalid input",
            "Error:",
            "FAILED",
            "command parse error",
            "object set operator error",
            "discard the setting",
            "Command cancelled",
            "Unknown action",
        ]

        for pattern in error_patterns:
            if pattern.lower() in output.lower():
                raise RuntimeError(
                   f"{device.get('Hostname')} cihazı komut hatası döndürdü:\n{output}"
                )

        return output

    finally:
        if connection:
            connection.disconnect()
        