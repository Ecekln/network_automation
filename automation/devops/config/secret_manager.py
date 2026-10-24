import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)


class SecretError(ValueError):
    pass


VENDOR_ENV_PREFIXES = {
    "cisco": "CISCO",
    "huawei": "HUAWEI",
    "fortigate": "FORTIGATE",
}


def get_device_credentials(device: dict) -> tuple[str, str]:
    vendor = str(device.get("Vendor", "")).strip().lower()

    if vendor not in VENDOR_ENV_PREFIXES:
        raise SecretError(
            f"Desteklenmeyen vendor: {vendor}"
        )

    prefix = VENDOR_ENV_PREFIXES[vendor]

    username = (
        os.getenv(f"{prefix}_USERNAME")
        or device.get("Username")
    )

    password = (
        os.getenv(f"{prefix}_PASSWORD")
        or device.get("Password")
    )

    if not username:
        raise SecretError(
            f"{vendor} için kullanıcı adı bulunamadı."
        )

    if not password:
        raise SecretError(
            f"{vendor} için parola bulunamadı."
        )

    return (
        str(username).strip(),
        str(password).strip(),
    )