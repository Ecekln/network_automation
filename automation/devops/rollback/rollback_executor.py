"""Üretilmiş rollback komutlarını cihaza uygular."""

from netmiko import ConnectHandler

from automation.devops.deploy.vendor_deployer import build_connection_params


ERROR_PATTERNS = [
    "invalid input",
    "incomplete command",
    "ambiguous command",
    "command fail",
    "return code",
    "error:",
    "failed",
    "unknown command",
    "unrecognized command",
]


def output_contains_error(output: str) -> bool:
    normalized_output = str(output).lower()

    return any(
        pattern in normalized_output
        for pattern in ERROR_PATTERNS
    )


def execute_rollback(
    device: dict,
    commands: list[str],
) -> dict:
    hostname = device.get(
        "Hostname",
        "Bilinmeyen cihaz",
    )
    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    rollback_commands = [
        str(command).strip()
        for command in commands
        if str(command).strip()
        and not str(command).strip().startswith("#")
    ]

    if not rollback_commands:
        return {
            "status": "SKIPPED",
            "message": (
                f"{hostname} için çalıştırılacak "
                "rollback komutu bulunamadı."
            ),
            "commands": [],
            "output": "",
        }

    if vendor not in {
        "cisco",
        "huawei",
        "fortigate",
    }:
        return {
            "status": "FAILED",
            "message": (
                f"{vendor} için rollback "
                "çalıştırma desteklenmiyor."
            ),
            "commands": rollback_commands,
            "output": "",
        }

    connection = None

    try:
        print(
            f"\n{hostname} gelişmiş rollback "
            "işlemi başlatılıyor..."
        )

        print("Rollback komutları:")

        for index, command in enumerate(
            rollback_commands,
            start=1,
        ):
            print(f"{index}. {command}")

        connection = ConnectHandler(
            **build_connection_params(device)
        )

        output = connection.send_config_set(
            rollback_commands,
            read_timeout=120,
        )

        if output_contains_error(output):
            return {
                "status": "FAILED",
                "message": (
                    f"{hostname} rollback sırasında "
                    "cihaz komut hatası döndürdü."
                ),
                "commands": rollback_commands,
                "output": output,
            }

        return {
            "status": "SUCCESS",
            "message": (
                f"{hostname} için rollback komutları "
                "başarıyla uygulandı."
            ),
            "commands": rollback_commands,
            "output": output,
        }

    except Exception as error:
        return {
            "status": "FAILED",
            "message": (
                f"{hostname} rollback hatası: {error}"
            ),
            "commands": rollback_commands,
            "output": "",
        }

    finally:
        if connection:
            connection.disconnect()
