from automation.utils.excel_reader import read_devices
from automation.utils.ssh import connect_device
import json
from pathlib import Path


def main():
    devices = read_devices("automation/devices/switches.xlsx")

    for device in devices:
        vendor = str(device["Vendor"]).strip().lower()

        if vendor != "cisco":
            continue

        print(f"Cisco cihazına bağlanılıyor: {device['Hostname']}")

        connection = None

        try:
            connection = connect_device(device)

            result = connection.send_command(
                "show interfaces status",
                use_textfsm=True
            )

            print("\nSonuç tipi:")
            print(type(result))

            print("\nPort durumları:\n")

            print(
                f"{'Port':<12}"
                f"{'İsim':<22}"
                f"{'Durum':<14}"
                f"{'VLAN':<12}"
                f"{'Hız':<12}"
            )

            print("-" * 72)

            for interface in result:
                print(
                    f"{interface.get('port', ''):<12}"
                    f"{interface.get('name', '')[:20]:<22}"
                    f"{interface.get('status', ''):<14}"
                    f"{interface.get('vlan_id', ''):<12}"
                    f"{interface.get('speed', ''):<12}"
                )
            
            output_data = {
                "device": {
                    "hostname": device["Hostname"],
                    "ip_address": device["IP_Adress"],
                    "vendor": device["Vendor"]
                },
              "interfaces": result
            }

            output_directory = Path("automation/output")
            output_directory.mkdir(parents=True, exist_ok=True)

            output_file = output_directory / "SW01_interfaces.json"

            with output_file.open("w", encoding="utf-8") as file:
                json.dump(
                    output_data,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            print(f"\nJSON dosyası oluşturuldu: {output_file}")
            

        except Exception as error:
            print(f"Hata oluştu: {error}")

        finally:
            if connection:
                connection.disconnect()
                print("\nBağlantı kapatıldı.")

        break


if __name__ == "__main__":
    main()