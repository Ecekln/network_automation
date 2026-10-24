import argparse
import os
import sys
from automation.utils.excel_reader import read_devices
from automation.devops.deploy.deploy_logger import write_deploy_log
from automation.devops.deploy.vendor_deployer import  (
    deploy_config,
    get_current_config,
)
from automation.devops.config.config_backup import save_config_backup
from automation.devops.config.config_verifier import verify_config
from automation.devops.deploy.deployment_result import write_deployment_result
from automation.devops.rollback.rollback_executor import execute_rollback
from automation.devops.rollback.state_collector import (
    capture_device_state,
)

from automation.devops.rollback.rollback_builder import (
    build_rollback_plan,
)

from automation.devops.rollback.rollback_command_builder import (
    build_rollback_commands,
)
from automation.devops.config.input_validator import (
    validate_devices,
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

EXCEL_PATH = os.path.join(
    BASE_DIR,
    "devices",
    "configurations.xlsx",
)

CONFIG_DIR = os.path.join(
    BASE_DIR,
    "output",
    "generated_configs",
)


def read_generated_config(hostname: str) -> list[str]:
    file_path = os.path.join(
        CONFIG_DIR,
        f"{hostname}_config.txt",
    )

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Konfigürasyon dosyası bulunamadı: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        commands = [
            line.rstrip()
            for line in file
            if line.strip()
        ]

    if not commands:
        raise ValueError(
            f"{hostname} için konfigürasyon dosyası boş."
        )

    return commands


def show_dry_run(device: dict, commands: list[str]) -> None:
    hostname = device.get("Hostname")
    ip_address = device.get("IP_Address")
    vendor = device.get("Vendor")

    print("\n" + "=" * 60)
    print("DRY-RUN / ÖN İZLEME")
    print(f"Cihaz     : {hostname}")
    print(f"IP adresi : {ip_address}")
    print(f"Vendor    : {vendor}")
    print("-" * 60)
    print("Gönderilmesi planlanan komutlar:")

    for number, command in enumerate(commands, start=1):
        print(f"{number:>2}. {command}")

    print("-" * 60)
    print("DİKKAT: Bu komutlar cihaza gönderilmedi.")
    print("=" * 60)


def get_arguments():
    parser = argparse.ArgumentParser(
        description="Network cihazları için konfigürasyon deploy aracı"
    )

    mode_group = parser.add_mutually_exclusive_group(required=True)

    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Komutları cihazlara göndermeden ön izleme yapar",
    )

    mode_group.add_argument(
        "--deploy",
        action="store_true",
        help="Konfigürasyonları cihazlara gönderir",
    )

    target_group = parser.add_mutually_exclusive_group(required=True)

    target_group.add_argument(
        "--device",
        type=str,
        help="Sadece belirtilen hostname için işlem yapar. Örnek: Elsa_9200 ",
    )

    target_group.add_argument(
        "--vendor",
        type=str,
        help="Sadece belirtilen vendor cihazları için işlem yapar. Örnek: cisco",
    )

    target_group.add_argument(
       "--all",
        action="store_true",
        help="Excel dosyasındaki tüm cihazlar için işlem yapar",
    )


    parser.add_argument(
    "--force-verification-failure",
    action="store_true",
    help=(
        "Rollback testi için doğrulamayı "
        "bilinçli olarak başarısız yapar."
    ),
    )

    return parser.parse_args()

def show_operation_plan(
    devices: list[dict],
    args,
) -> None:
    print("\n" + "=" * 60)
    print("İŞLEM PLANI")
    print("-" * 60)

    mode = "DEPLOY" if args.deploy else "DRY-RUN"
    print(f"Mod          : {mode}")

    if args.device:
        target = f"Tek cihaz ({args.device})"
    elif args.vendor:
        target = f"Vendor ({args.vendor})"
    else:
        target = "Tüm cihazlar"

    print(f"Hedef        : {target}")
    print(f"Toplam cihaz : {len(devices)}")
    print("-" * 60)

    for index, device in enumerate(devices, start=1):
        hostname = device.get("Hostname", "Bilinmeyen")
        vendor = device.get("Vendor", "Bilinmeyen")
        ip_address = device.get("IP_Address", "Bilinmeyen")

        print(
            f"{index}. {hostname} | "
            f"{vendor} | {ip_address}"
        )

    print("=" * 60)


def confirm_deploy(
    device_count: int,
    deploy_all: bool = False,
) -> bool:
    print("\nDİKKAT!")
    print("Deploy modu gerçek cihazlarda değişiklik yapabilir.")
    print(f"Hedef cihaz sayısı: {device_count}")

    expected_text = (
        "DEPLOY-ALL"
        if deploy_all
        else "DEPLOY"
    )

    answer = input(
        f"Devam etmek için {expected_text} yazın: "
    )

    return answer.strip() == expected_text

def main() -> None:
    args = get_arguments()
    devices = read_devices(EXCEL_PATH)
    devices = validate_devices(devices)

    if args.device:
        devices = [
            device
            for device in devices
            if str(device.get("Hostname", "")).strip().lower()
            == args.device.strip().lower()
        ]
        

        if not devices:
            print(f"{args.device} isimli cihaz Excel dosyasında bulunamadı.")
            sys.exit(1)

        print(
            f"\nTek cihaz seçildi: "
            f"{devices[0].get('Hostname')}"
        )

    elif args.vendor:
        selected_vendor = args.vendor.strip().lower()

        devices = [
            device
            for device in devices
            if str(device.get("Vendor", "")).strip().lower()
            == selected_vendor
        ]

        if not devices:
            print(
                f"{args.vendor} vendorına ait cihaz "
                "Excel dosyasında bulunamadı."
            )
            sys.exit(1)

        print(
            f"\n{args.vendor} vendorına ait "
            f"{len(devices)} cihaz için işlem yapılacak."
        )
      
    elif args.all:
        print(
            f"\nExcel dosyasındaki toplam "
            f"{len(devices)} cihaz için işlem yapılacak."
        )

    
    show_operation_plan(
        devices=devices,
        args=args,
    )

    if args.deploy:
        confirmed = confirm_deploy(
            device_count=len(devices),
            deploy_all=args.all,
        )

        if not confirmed:
            print(
                "\nDeploy işlemi kullanıcı tarafından "
                "onaylanmadı. İşlem iptal edildi."
            )
            sys.exit(0)

    successful = 0
    failed = 0
    rolled_back = 0

    for device in devices:
        hostname = device.get("Hostname")

        if not hostname:
            print("Hostname eksik olduğu için satır atlandı.")
            failed += 1
            continue

        try:
            overall_status = None
            commands = read_generated_config(hostname)

            if args.dry_run:
                show_dry_run(device, commands)

                write_deploy_log(
                    device=device,
                    operation="DRY-RUN",
                    status="SUCCESS",
                    message="Komutlar ön izleme olarak gösterildi.",
                    commands=commands,
                )
            
            elif args.deploy:
                pre_state = capture_device_state(device)
                current_config = get_current_config(device)
                backup_path = save_config_backup(device, current_config)

                print(f"{hostname} backup alındı: {backup_path}")

                output = deploy_config(device, commands)

                verification = verify_config(
                    device,
                    commands,
                     force_failure=args.force_verification_failure,
                )
                
                post_state = capture_device_state(device)

                rollback_plan = build_rollback_plan(
                    vendor=device["Vendor"],
                    pre_state=pre_state["state"],
                    post_state=post_state["state"],
                )

                rollback_commands = build_rollback_commands(
                    rollback_plan
                )

                rollback_execution = {
                    "status": "NOT_RUN",
                    "message": "Rollback çalıştırılmadı.",
                    "commands": [],
                }

                rollback_needed = (
                    verification["status"] == "FAILED"
                    and rollback_plan["rollback_required"]
                )

                if rollback_needed:
                    rollback_execution = {
                        "status": "READY",
                        "message": "Doğrulama başarısız. Rollback hazır.",
                        "commands": rollback_commands,
                    }

                elif verification["status"] == "SKIPPED":
                    rollback_execution = {
                        "status": "NOT_REQUIRED",
                        "message": "Doğrulama atlandı. Rollback gerekli değil.",
                        "commands": [],
                    }

                else:
                    if verification["status"] == "SUCCESS":
                        rollback_message = "Doğrulama başarılı. Rollback gerekli değil."
                    else:
                        rollback_message = (
                            "Doğrulama başarısız oldu ancak geri alınacak "
                            "bir konfigürasyon değişikliği bulunamadı."
                        )

                    rollback_execution = {
                        "status": "NOT_REQUIRED",
                        "message": rollback_message,
                        "commands": [],
                    }
                if rollback_needed:
                
                    print("\nROLLBACK GEREKLİ")
                    print("-" * 60)
                    print("Doğrulama başarısız oldu.")
                    print("Rollback komutları:")

                    for index, command in enumerate(rollback_commands, start=1):
                        print(f"{index}. {command}")

                    answer = input(
                     "\nRollback yapmak istiyor musunuz? "
                      "Devam etmek için YES yazın: "
                    ).strip()

                    if answer == "YES":
                        rollback_execution = execute_rollback(
                            device=device,
                            commands=rollback_commands,
                     )
                    else:
                        rollback_execution = {
                            "status": "CANCELLED",
                            "message": "Rollback kullanıcı tarafından iptal edildi.",
                            "commands": rollback_commands,
                        }
                if verification["status"] in ["SUCCESS", "SKIPPED"]:
                    overall_status = "SUCCESS"

                elif rollback_execution["status"] == "SUCCESS":
                    overall_status = "ROLLED_BACK"

                elif rollback_execution["status"] == "CANCELLED":
                    overall_status = "ROLLBACK_CANCELLED"

                else:
                    overall_status = "FAILED"


                print("\nROLLBACK DURUMU")
                print("-" * 60)
                print(f"Gerekli mi : {rollback_needed}")
                print(f"Durum      : {rollback_execution['status']}")
                print(f"Mesaj      : {rollback_execution['message']}")

                print("\nDOĞRULAMA SONUCU")
                print("-" * 60)
                print(f"Durum : {verification['status']}")
                print(f"Mesaj : {verification['message']}")

                write_deployment_result(
                    device=device,
                    deployment_status=overall_status,
                    verification_status=verification["status"],
                    backup_file=backup_path,
                    commands=commands,
                    rollback_required=rollback_plan["rollback_required"],
                    rollback_status=rollback_execution["status"],
                    rollback_message=rollback_execution["message"],
                    pre_state=pre_state,
                    post_state=post_state,
                    rollback_plan=rollback_plan,
                    rollback_commands=rollback_commands,
                    rollback_execution=rollback_execution,
                )

                write_deploy_log(
                    device=device,
                    operation="DEPLOY",
                    status=overall_status,
                    message=(
                        rollback_execution["message"]
                        if overall_status in ["ROLLED_BACK", "ROLLBACK_CANCELLED"]
                        else verification["message"]
                        if overall_status == "FAILED"
                        else "Konfigürasyon başarıyla gönderildi ve doğrulandı."
                    ),
                    commands=commands,
                )

                print("\n" + "=" * 60)
                print(f"{hostname} DEPLOY ÇIKTISI")
                print("-" * 60)
                print(output)
                print("=" * 60)

            if args.dry_run:
                successful += 1

            elif overall_status == "SUCCESS":
                successful += 1

            elif overall_status == "ROLLED_BACK":
                rolled_back += 1

            elif overall_status == "ROLLBACK_CANCELLED":
                failed += 1
            else:
                failed += 1

        except Exception as error:

            write_deploy_log(
                device=device,
                operation="DEPLOY" if args.deploy else "DRY-RUN",
                status="FAILED",
                message=str(error),
                commands=commands if "commands" in locals() else [],
            )
            
            print(f"{hostname} için hata: {error}")
            failed += 1

    print("\n" + "=" * 60)
    print("İŞLEM ÖZETİ")
    print(f"Başarılı cihaz sayısı : {successful}")
    print(f"Rollback yapılan cihaz : {rolled_back}")
    print(f"Başarısız cihaz sayısı: {failed}")
    print("=" * 60)


if __name__ == "__main__":
    main()