import argparse
import os

from automation.utils.excel_reader import read_devices
from automation.devops.rollback.state_collector import capture_device_state


BASE_DIR = os.path.dirname(os.path.dirname(__file__))

EXCEL_PATH = os.path.join(
    BASE_DIR,
    "devices",
    "configurations.xlsx",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--device",
        required=True,
        help="Test edilecek cihaz hostname değeri",
    )

    args = parser.parse_args()

    devices = read_devices(EXCEL_PATH)

    selected_devices = [
        device
        for device in devices
        if str(device.get("Hostname", "")).strip().lower()
        == args.device.strip().lower()
    ]

    if not selected_devices:
        raise ValueError(
            f"{args.device} isimli cihaz bulunamadı."
        )

    result = capture_device_state(selected_devices[0])

    print("\n" + "=" * 60)
    print("DEVICE STATE")
    print("=" * 60)
    print(result)


if __name__ == "__main__":
    main()
