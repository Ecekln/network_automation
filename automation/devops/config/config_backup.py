from datetime import datetime
from pathlib import Path


AUTOMATION_DIR = Path(__file__).resolve().parents[2]
BACKUP_DIR = AUTOMATION_DIR / "output" / "backups"


def save_config_backup(
    device: dict,
    config_output: str,
) -> str:
    """
    Cihazın mevcut konfigürasyon çıktısını dosyaya kaydeder.
    """

    hostname = str(device.get("Hostname", "unknown")).strip()
    vendor = str(device.get("Vendor", "unknown")).strip().lower()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    device_backup_dir = BACKUP_DIR / hostname
    device_backup_dir.mkdir(parents=True, exist_ok=True)

    backup_file = device_backup_dir / (
        f"{hostname}_{vendor}_{timestamp}_backup.txt"
    )

    backup_file.write_text(
        config_output,
        encoding="utf-8",
    )

    return str(backup_file)