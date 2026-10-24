import os

from automation.devops.deploy.vendor_deployer import check_connection
from automation.utils.excel_reader import read_devices


BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

EXCEL_PATH = os.path.join(
    BASE_DIR,
    "devices",
    "configurations.xlsx",
)


def main() -> None:
    devices = read_devices(EXCEL_PATH)

    successful = 0
    failed = 0

    for device in devices:
        hostname = device.get("Hostname", "Bilinmeyen cihaz")

        try:
            prompt = check_connection(device)

            print(f"{hostname} bağlantısı başarılı.")
            print(f"Prompt: {prompt}")
            print("-" * 50)

            successful += 1

        except Exception as error:
            print(f"{hostname} bağlantısı başarısız.")
            print(f"Hata: {error}")
            print("-" * 50)

            failed += 1

    print("\nBAĞLANTI TESTİ ÖZETİ")
    print(f"Başarılı: {successful}")
    print(f"Başarısız: {failed}")


if __name__ == "__main__":
    main()