import os
import json
from automation.utils.excel_reader import read_devices
from automation.utils.ssh import connect_device

# Cisco ayrıştırıcı modüllerini içeri alıyoruz
from automation.parsers.cisco_parser import (
    parse_cisco_version,
    parse_cisco_cpu,
    parse_cisco_memory,
    parse_cisco_interfaces
)
#huawei için ayrıştırıcı modul
from automation.parsers.huawei_parser import (
    parse_huawei_version,
    parse_huawei_cpu,
    parse_huawei_memory,
    parse_huawei_interfaces
)

from automation.parsers.fortigate_parser import (
    parse_fortigate_version,
    parse_fortigate_model,
    parse_fortigate_build,
    parse_fortigate_hostname,
    parse_fortigate_serial_number,
    parse_fortigate_license_status,
    parse_fortigate_operation_mode,
    parse_fortigate_ha_mode,
    parse_fortigate_cpu,
    parse_fortigate_memory,
    parse_fortigate_uptime,
    parse_fortigate_interfaces,
)

def get_commands(vendor):
    vendor = vendor.strip().lower()

    if vendor == "fortigate":
        return {
            "version": "get system status",
            "performance": "get system performance status",
            "interfaces": "get system interface physical",
        }
    if vendor == "cisco":
        return {
            "version": "show version",
            "cpu": "show processes cpu",
            "memory": "show memory statistics",
            "interfaces": "show interfaces status",
        }
    if vendor == "huawei":
        return {
            "version": "display version",
            "cpu": "display cpu-usage",
            "memory": "display memory-usage",
            "interfaces": "display interface brief",
        }
    raise ValueError(f"Desteklenmeyen üretici: {vendor}")

def process_cisco_data(information_name, output, health_report):
    """
    Cisco cihazından gelen çıktıyı ilgili parse fonksiyonuna gönderir.
    """
    if information_name == "version":
        version = parse_cisco_version(output)
        health_report["os_version"] = version
        print(f"OS Sürümü        : {version}")

    elif information_name == "cpu":
        cpu_usage = parse_cisco_cpu(output)
        health_report["cpu_percent"] = cpu_usage
        print(f"CPU Kullanımı     : %{cpu_usage}" if cpu_usage is not None else "CPU kullanımı bulunamadı.")

    elif information_name == "memory":
        memory_usage = parse_cisco_memory(output)
        health_report["memory_percent"] = memory_usage
        print(f"Bellek Kullanımı  : %{memory_usage}" if memory_usage is not None else "Bellek kullanımı bulunamadı.")

    elif information_name == "interfaces":
        interface_data = parse_cisco_interfaces(output)
        health_report["interfaces"] = interface_data

        if interface_data:
            print(f"Toplam Port       : {interface_data['total']}")
            print(f"Aktif Port        : {interface_data['up']}")
            print(f"Kapalı Port       : {interface_data['down']}")
            print(f"Diğer Durumlar    : {interface_data['other']}")

            print("\nPort Detayları:")

            for interface in interface_data.get("details", []):
                print(
                    f"- {interface.get('port', '-')} | "
                    f"Durum: {interface.get('status', 'other')} | "
                    f"IP: {interface.get('ip_address') or '-'} | "
                    f"Mod: {interface.get('mode') or '-'} | "
                    f"Hız: {interface.get('speed') or '-'} | "
                    f"Duplex: {interface.get('duplex') or '-'}"
                )

    else:
        print("Arayüz bilgisi ayrıştırılamadı.")

def process_huawei_data(information_name, output, health_report):
    """
    Huawei cihazından gelen çıktıyı ilgili parse fonksiyonuna gönderir.
    """
    if information_name == "version":
        version = parse_huawei_version(output)
        health_report["os_version"] = version
        print(f"OS Sürümü        : {version}")

    elif information_name == "cpu":
        cpu_usage = parse_huawei_cpu(output)
        health_report["cpu_percent"] = cpu_usage
        print(f"CPU Kullanımı     : %{cpu_usage}" if cpu_usage is not None else "CPU kullanımı bulunamadı.")

    elif information_name == "memory":
        memory_usage = parse_huawei_memory(output)
        health_report["memory_percent"] = memory_usage
        print(f"Bellek Kullanımı  : %{memory_usage}" if memory_usage is not None else "Bellek kullanımı bulunamadı.")

    elif information_name == "interfaces":
        interface_data = parse_huawei_interfaces(output)
        health_report["interfaces"] = interface_data

        if interface_data:
            print(f"Toplam Port       : {interface_data['total']}")
            print(f"Aktif Port        : {interface_data['up']}")
            print(f"Kapalı Port       : {interface_data['down']}")
            print(f"Diğer Durumlar    : {interface_data['other']}")

            print("\nPort Detayları:")

            for interface in interface_data["details"]:
                raw_status = interface.get("raw_status") or {}

                print(
                    f"- {interface['port']} | "
                    f"Durum: {interface['status']} | "
                    f"Physical: {raw_status.get('physical', '-')} | "
                    f"Protocol: {raw_status.get('protocol', '-')} | "
                    f"IP: {interface['ip_address'] or '-'}"
                )
    else:
        print("Arayüz bilgisi ayrıştırılamadı.")

def process_fortigate_data(information_name, output, health_report):

    if information_name == "version":
        hostname = parse_fortigate_hostname(output)
        model = parse_fortigate_model(output)
        version = parse_fortigate_version(output)
        build = parse_fortigate_build(output)
        serial_number = parse_fortigate_serial_number(output)
        license_status = parse_fortigate_license_status(output)
        operation_mode = parse_fortigate_operation_mode(output)
        ha_mode = parse_fortigate_ha_mode(output)

        health_report["hostname"] = hostname
        health_report["model"] = model
        health_report["os_version"] = version
        health_report["build"] = build
        health_report["serial_number"] = serial_number
        health_report["license_status"] = license_status
        health_report["operation_mode"] = operation_mode
        health_report["ha_mode"] = ha_mode

        print(f"Hostname          : {hostname or 'Bulunamadı'}")
        print(f"Model             : {model or 'Bulunamadı'}")
        print(f"OS Sürümü         : {version or 'Bulunamadı'}")
        print(f"Build             : {build or 'Bulunamadı'}")
        print(f"Seri Numarası     : {serial_number or 'Bulunamadı'}")
        print(f"Lisans Durumu     : {license_status or 'Bulunamadı'}")
        print(f"Çalışma Modu      : {operation_mode or 'Bulunamadı'}")
        print(f"HA Modu           : {ha_mode or 'Bulunamadı'}")

    elif information_name == "performance":
        cpu = parse_fortigate_cpu(output)
        memory = parse_fortigate_memory(output)
        uptime = parse_fortigate_uptime(output)

        health_report["cpu_percent"] = cpu
        health_report["memory_percent"] = memory
        health_report["uptime"] = uptime

        print(
            f"CPU Kullanımı     : %{cpu}"
            if cpu is not None
            else "CPU kullanımı bulunamadı."
        )

        print(
            f"Bellek Kullanımı  : %{memory}"
            if memory is not None
            else "Bellek kullanımı bulunamadı."
        )

        if uptime:
            print(
                f"Çalışma Süresi    : "
                f"{uptime.get('days', 0)} gün, "
                f"{uptime.get('hours', 0)} saat, "
                f"{uptime.get('minutes', 0)} dakika"
            )
        else:
            print("Çalışma süresi bulunamadı.")

    elif information_name == "interfaces":
        interface_data = parse_fortigate_interfaces(output)

        health_report["interfaces"] = interface_data

        print(f"Toplam Port       : {interface_data.get('total', 0)}")
        print(f"Aktif Port        : {interface_data.get('up', 0)}")
        print(f"Kapalı Port       : {interface_data.get('down', 0)}")
        print(f"Diğer Durumlar    : {interface_data.get('other', 0)}")

        print("\nPort Detayları:")

        for interface in interface_data.get("details", []):
            print(
                f"- {interface.get('port', '-')} | "
                f"Durum: {interface.get('status', 'other')} | "
                f"Hız: {interface.get('speed') or '-'} | "
                f"Duplex: {interface.get('duplex') or '-'}"
            )

def main():
    devices = read_devices("automation/devices/switches.xlsx")
    all_reports = []

    for device in devices:
        connection = None
        vendor = device["Vendor"].strip().lower()

        print("\n" + "=" * 60)
        print(f"Cihaz    : {device['Hostname']}")
        print(f"Üretici  : {device['Vendor']}")
        print(f"IP Adresi: {device['IP_Adress']}")
        print("=" * 60)

        try:
            connection = connect_device(device)
            print("Bağlantı başarılı.")

            health_report = {
                "hostname": device["Hostname"],
                "ip_address": device["IP_Adress"],
                "vendor": device["Vendor"],
                "model": None,
                "serial_number": None,
                "os_version": None,
                "build": None,
                "license_status": None,
                "operation_mode": None,
                "ha_mode": None,
                "cpu_percent": None,
                "memory_percent": None,
                "uptime": None,
                "interfaces": {}
            }

            commands = get_commands(device["Vendor"])

            for information_name, command in commands.items():
                print(f"\n--- {information_name.upper()} ---")
                print(f"Komut: {command}")

                # Cisco arayüz sorgusu için TextFSM kullanımı
                use_tfsm = (vendor == "cisco" and information_name == "interfaces")
                
                output = connection.send_command(
                    command,
                    use_textfsm=use_tfsm,
                    read_timeout=30
                )

                # Üreticiye göre ilgili işleme fonksiyonunu çağırıyoruz
                if vendor == "cisco":
                    process_cisco_data(information_name, output, health_report)
                
                elif vendor == "huawei":
                    process_huawei_data(information_name, output, health_report)

                elif vendor == "fortigate":
                    if information_name == "interfaces":
                        print("\n===== FORTIGATE HAM INTERFACE ÇIKTISI =====")
                        print(output)
                        print("===== HAM ÇIKTI BİTTİ =====\n")

                    process_fortigate_data(
                        information_name,
                        output,
                        health_report
                    )

                
                else:
                    print("Ham çıktı alındı, henüz bu üretici için ayrıştırıcı yazılmadı.") 
            

            print("\nSağlık Raporu Özeti:")
            print(health_report)
            all_reports.append(health_report)

        except Exception as error:
            print(f"\nHata oluştu: {error}")

        finally:
            if connection:
                connection.disconnect()
                print("\nBağlantı kapatıldı.")

    # Tüm cihazların raporunu JSON olarak kaydetme
    os.makedirs("automation/output", exist_ok=True)
    
    with open("automation/output/health_report.json", "w", encoding="utf-8") as json_file:
        json.dump(all_reports, json_file, indent=4, ensure_ascii=False)

    print("\nJSON raporu başarıyla oluşturuldu.")

if __name__ == "__main__":
    main()