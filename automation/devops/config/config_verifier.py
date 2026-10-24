import re
from netmiko import ConnectHandler
from automation.devops.deploy.vendor_deployer import build_connection_params
from automation.monitoring.snmp.snmp_client import (
    SNMPClient,
    SNMPError,
)


def extract_vlan_ids(commands: list[str]) -> list[int]:
    vlan_ids = []

    for command in commands:
        match = re.search(
            r"^(?:vlan|vlan batch|set vlanid)\s+(\d+)$",
            command.strip(),
            re.IGNORECASE,
        )

        if match:
            vlan_id = int(match.group(1))

            if vlan_id not in vlan_ids:
                vlan_ids.append(vlan_id)

    return vlan_ids


def extract_cisco_expected_settings(commands: list[str]) -> dict:
    expected = {
        "hostname": None,
        "domain_name": None,
        "ssh_version": None,
        "snmp_community": None,
        "syslog_server": None,
    }

    for command in commands:
        command = command.strip()
        hostname_match = re.match(
            r"^hostname\s+(\S+)$",
            command,
            re.IGNORECASE,
        )

        if hostname_match:
            expected["hostname"] = (
                 hostname_match.group(1)
            )

        domain_match = re.match(
            r"^ip domain-name\s+(.+)$",
            command,
            re.IGNORECASE,
        )
        if domain_match:
            expected["domain_name"] = domain_match.group(1).strip()

        ssh_match = re.match(
            r"^ip ssh version\s+(\d+)$",
            command,
            re.IGNORECASE,
        )
        if ssh_match:
            expected["ssh_version"] = ssh_match.group(1)

        snmp_match = re.match(
            r"^snmp-server community\s+(\S+)",
            command,
            re.IGNORECASE,
        )
        if snmp_match:
            expected["snmp_community"] = snmp_match.group(1)

        syslog_match = re.match(
            r"^logging host\s+(\S+)",
            command,
            re.IGNORECASE,
        )
        if syslog_match:
            expected["syslog_server"] = syslog_match.group(1)

    return expected


def verify_cisco_config(
    connection,
    commands: list[str],
) -> dict:
    vlan_ids = extract_vlan_ids(commands)
    expected = extract_cisco_expected_settings(commands)

    successful_checks = []
    failed_checks = []

    # Hostname doğrulaması
    expected_hostname = expected.get(
        "hostname"
    )

    if expected_hostname:

        hostname_output = (
            connection.send_command(
                "show running-config | include ^hostname",
                read_timeout=60,
            )
        )

        hostname_pattern = (
            rf"(?mi)^hostname\s+"
            rf"{re.escape(expected_hostname)}\s*$"
        )

        if re.search(
            hostname_pattern,
            hostname_output,
        ):
            successful_checks.append(
                f"Hostname doğrulandı: "
                f"{expected_hostname}"
            )

        else:
            failed_checks.append(
                f"Hostname doğrulanamadı: "
                f"{expected_hostname}"
            )

    # VLAN doğrulaması
    if vlan_ids:
        vlan_output = connection.send_command(
            "show vlan brief",
            read_timeout=60,
        )

        missing_vlans = []

        for vlan_id in vlan_ids:
            pattern = rf"(?m)^\s*{vlan_id}\s+"

            if not re.search(pattern, vlan_output):
                missing_vlans.append(vlan_id)

        if missing_vlans:
            failed_checks.append(
                f"VLAN doğrulanamadı: {missing_vlans}"
            )
        else:
            successful_checks.append(
                f"VLAN doğrulandı: {vlan_ids}"
            )

    # Domain name ve SSH version doğrulaması
    if expected.get("domain_name") or expected.get("ssh_version"):
        ssh_output = connection.send_command(
            "show running-config | include domain|ip ssh version",
            read_timeout=60,
        )

        domain_name = expected.get("domain_name")

        if domain_name:
            domain_pattern = (
                rf"(?mi)^ip domain(?:-|\s+)name\s+"
                rf"{re.escape(domain_name)}\s*$"
            )

            if re.search(domain_pattern, ssh_output):
                successful_checks.append(
                    f"Domain name doğrulandı: {domain_name}"
                )
            else:
                failed_checks.append(
                    f"Domain name doğrulanamadı: {domain_name}"
                )

        ssh_version = expected.get("ssh_version")

        if ssh_version:
            ssh_pattern = (
                rf"(?mi)^ip ssh version\s+"
                rf"{re.escape(str(ssh_version))}\s*$"
            )

            if re.search(ssh_pattern, ssh_output):
                successful_checks.append(
                    f"SSH version doğrulandı: {ssh_version}"
                )
            else:
                failed_checks.append(
                    f"SSH version doğrulanamadı: {ssh_version}"
                )

    # SNMP doğrulaması
    snmp_community = expected.get("snmp_community")

    if snmp_community:
        snmp_output = connection.send_command(
            "show running-config | include ^snmp-server community",
            read_timeout=60,
        )

        snmp_pattern = (
            rf"(?mi)^snmp-server community\s+"
            rf"{re.escape(snmp_community)}(?:\s+RO|\s+RW)?\s*$"
        )

        if re.search(snmp_pattern, snmp_output):
            successful_checks.append(
                f"SNMP community doğrulandı: {snmp_community}"
            )
        else:
            failed_checks.append(
                f"SNMP community doğrulanamadı: {snmp_community}"
            )

    if failed_checks:
        status = "FAILED"
    else:
        status = "SUCCESS"

    all_messages = successful_checks + failed_checks

    if not all_messages:
        status = "SKIPPED"
        message = "Doğrulanacak Cisco ayarı bulunamadı."
    else:
        message = " | ".join(all_messages)

    return {
        "status": status,
        "message": message,
        "successful_checks": successful_checks,
        "failed_checks": failed_checks,
    }

def extract_huawei_expected_settings(commands: list[str]) -> dict:
    expected = {
        "hostname": None,
        "stelnet_enabled": False,
        "ssh_username": None,
        "snmp_community": None,
        "syslog_server": None,
    }

    for command in commands:
        command = command.strip()

        hostname_match = re.match(
            r"^sysname\s+(\S+)$",
            command,
            re.IGNORECASE,
        )

        if hostname_match:
            expected["hostname"] = (
                hostname_match.group(1)
        )

        if re.match(
            r"^stelnet server enable$",
            command,
            re.IGNORECASE,
        ):
            expected["stelnet_enabled"] = True

        ssh_match = re.match(
            r"^ssh user\s+(\S+)\s+service-type\s+stelnet$",
            command,
            re.IGNORECASE,
        )
        if ssh_match:
            expected["ssh_username"] = ssh_match.group(1)

        snmp_match = re.match(
            r"^snmp-agent community read\s+(\S+)$",
            command,
            re.IGNORECASE,
        )
        if snmp_match:
            expected["snmp_community"] = snmp_match.group(1)

        syslog_match = re.match(
            r"^info-center loghost\s+(\S+)$",
            command,
            re.IGNORECASE,
        )
        if syslog_match:
            expected["syslog_server"] = syslog_match.group(1)

    return expected


def verify_huawei_config(
    connection,
    commands: list[str],
) -> dict:
    vlan_ids = extract_vlan_ids(commands)
    expected = extract_huawei_expected_settings(commands)

    successful_checks = []
    failed_checks = []

    # Huawei hostname / sysname doğrulaması
    expected_hostname = expected.get(
        "hostname"
    )

    if expected_hostname:

        hostname_output = connection.send_command(
            "display current-configuration | include sysname",
            read_timeout=60,
        )

        hostname_pattern = (
            rf"(?mi)^\s*sysname\s+"
            rf"{re.escape(expected_hostname)}\s*$"
        )

        if re.search(
            hostname_pattern,
            hostname_output,
        ):
            successful_checks.append(
                f"Hostname doğrulandı: "
                f"{expected_hostname}"
            )

        else:
            failed_checks.append(
                f"Hostname doğrulanamadı: "
                f"{expected_hostname}"
            )

    if vlan_ids:
        vlan_output = connection.send_command(
            "display vlan",
            read_timeout=60,
        )

        missing_vlans = []

        for vlan_id in vlan_ids:
            pattern = rf"(?m)^\s*{vlan_id}\s+"

            if not re.search(pattern, vlan_output):
                missing_vlans.append(vlan_id)

        if missing_vlans:
            failed_checks.append(
                f"VLAN doğrulanamadı: {missing_vlans}"
            )
        else:
            successful_checks.append(
                f"VLAN doğrulandı: {vlan_ids}"
            )

    if expected["stelnet_enabled"]:
        ssh_output = connection.send_command(
            "display current-configuration | include stelnet|ssh user",
            read_timeout=60,
        )

        if re.search(
            r"(?mi)^stelnet server enable\s*$",
            ssh_output,
        ):
            successful_checks.append(
                "Stelnet servisi doğrulandı"
            )
        else:
            failed_checks.append(
                "Stelnet servisi doğrulanamadı"
            )

        username = expected["ssh_username"]

        if username:
            user_exists_pattern = (
                rf"(?mi)^ssh user\s+"
                rf"{re.escape(username)}\s*$"
            )

            service_pattern = (
                rf"(?mi)^ssh user\s+"
                rf"{re.escape(username)}\s+"
                rf"service-type\s+(?:stelnet|all)\s*$"
            )

            if (
                re.search(user_exists_pattern, ssh_output)
                and re.search(service_pattern, ssh_output)
            ):
                successful_checks.append(
                    f"SSH kullanıcısı doğrulandı: {username}"
                )
            else:
                failed_checks.append(
                f"SSH kullanıcısı doğrulanamadı: {username}"
                )

    if expected["snmp_community"]:
        snmp_output = connection.send_command(
            "display current-configuration | include snmp-agent community",
            read_timeout=60,
        )

        snmp_pattern = (
            r"(?mi)^snmp-agent community read "
            r"(?:cipher\s+\S+|\S+)"
        )

        if re.search(snmp_pattern, snmp_output):
            successful_checks.append(
                "SNMP read community yapılandırması doğrulandı"
            )
        else:
           failed_checks.append(
                "SNMP read community yapılandırması doğrulanamadı"
            )

    if expected["syslog_server"]:
        syslog_output = connection.send_command(
            "display current-configuration | include info-center loghost",
            read_timeout=60,
        )

        server = expected["syslog_server"]

        syslog_pattern = (
            rf"(?mi)^info-center loghost\s+"
            rf"{re.escape(server)}\s*$"
        )

        if re.search(syslog_pattern, syslog_output):
            successful_checks.append(
                f"Syslog sunucusu doğrulandı: {server}"
            )
        else:
            failed_checks.append(
                f"Syslog sunucusu doğrulanamadı: {server}"
            )

    if not successful_checks and not failed_checks:
        return {
            "status": "SKIPPED",
            "message": "Doğrulanacak Huawei ayarı bulunamadı.",
        }

    if failed_checks:
        return {
            "status": "FAILED",
            "message": " | ".join(
                successful_checks + failed_checks
            ),
            "successful_checks": successful_checks,
            "failed_checks": failed_checks,
        }

    return {
        "status": "SUCCESS",
        "message": " | ".join(successful_checks),
        "successful_checks": successful_checks,
        "failed_checks": [],
    }


def verify_fortigate_config(
    connection,
    commands: list[str],
    device: dict,
) -> dict:

    successful_checks = []
    failed_checks = []

    expected_hostname = None
    current_interface = None
    expected_ssh_interface = None
    expected_allowaccess = []
    expected_snmp_community = None
    in_snmp_community = False
    expected_snmp_interface = None
    expected_snmp_access = False
    expected_snmp_global = False

    for command in commands:

        command = str(command).strip()

        if command.lower() == "config system snmp sysinfo":
            expected_snmp_global = True

        if command.lower() == "append allowaccess snmp":
            expected_snmp_access = True

            if current_interface:
                expected_snmp_interface = (
                    current_interface
                )

        if command.lower() == "config system snmp community":
            in_snmp_community = True
            continue

        if (
            in_snmp_community
            and command.lower() == "end"
        ):
            in_snmp_community = False
            continue

        if in_snmp_community:

            snmp_name_match = re.match(
                r'^set name\s+"?([^"]+)"?$',
                command,
                re.IGNORECASE,
            )

            if snmp_name_match:
                expected_snmp_community = (
                    snmp_name_match
                    .group(1)
                    .strip()
                )

        hostname_match = re.match(
            r'^set hostname\s+"?([^"]+)"?$',
            command,
            re.IGNORECASE,
        )
        edit_match = re.match(
            r'^edit\s+"?([^"]+)"?$',
            command,
            re.IGNORECASE,
        )

        if edit_match:
            current_interface = (
                edit_match.group(1)
            )


        allowaccess_match = re.match(
            r"^set allowaccess\s+(.+)$",
            command,
            re.IGNORECASE,
        )

        if (
            allowaccess_match
            and current_interface
        ):

            expected_allowaccess = (
                allowaccess_match
                .group(1)
                .lower()
                .split()
            )

            if "ssh" in expected_allowaccess:
                expected_ssh_interface = (
                    current_interface
                )

        if hostname_match:
            expected_hostname = (
                hostname_match.group(1).strip()
            )

    # Hostname değişikliği varsa doğrula
    if expected_hostname:

        output = connection.send_command(
            "get system status",
            read_timeout=60,
        )

        hostname_pattern = (
            rf"(?mi)^Hostname:\s*"
            rf"{re.escape(expected_hostname)}\s*$"
        )

        if re.search(
            hostname_pattern,
            output,
        ):
            successful_checks.append(
                f"Hostname doğrulandı: "
                f"{expected_hostname}"
            )

        else:
            failed_checks.append(
                f"Hostname doğrulanamadı: "
                f"{expected_hostname}"
            )

    # FortiGate SNMP community doğrulaması
    if expected_snmp_community:

        snmp_output = connection.send_command(
            "show system snmp community",
            read_timeout=60,
        )

        snmp_pattern = (
            rf'(?mi)^\s*set name\s+"?'
            rf'{re.escape(expected_snmp_community)}'
            rf'"?\s*$'
        )

        if re.search(
            snmp_pattern,
            snmp_output,
        ):
            successful_checks.append(
                f"SNMP community doğrulandı: "
                f"{expected_snmp_community}"
            )
        else:
            failed_checks.append(
                f"SNMP community doğrulanamadı: "
                f"{expected_snmp_community}"
            )

    # FortiGate global SNMP doğrulaması
    if expected_snmp_global:

        sysinfo_output = connection.send_command(
            "show system snmp sysinfo",
            read_timeout=60,
        )

        if re.search(
            r"(?mi)^\s*set status enable\s*$",
            sysinfo_output,
        ):
            successful_checks.append(
                "FortiGate global SNMP aktif."
            )
        else:
            failed_checks.append(
                "FortiGate global SNMP aktif değil."
            )


# FortiGate interface SNMP erişimi doğrulaması
    if (
        expected_snmp_access
        and expected_snmp_interface
    ):

        interface_output = connection.send_command(
            (
                "show system interface "
                f"{expected_snmp_interface}"
            ),
            read_timeout=60,
        )

        allowaccess_match = re.search(
            r"(?mi)^\s*set allowaccess\s+(.+)$",
            interface_output,
        )

        if allowaccess_match:

            current_access = (
                allowaccess_match
                .group(1)
                .lower()
                .split()
            )

            if "snmp" in current_access:
                successful_checks.append(
                    "SNMP interface erişimi doğrulandı: "
                    f"{expected_snmp_interface}"
                )
            else:
                failed_checks.append(
                    "SNMP interface erişimi doğrulanamadı: "
                    f"{expected_snmp_interface}"
                )

        else:
            failed_checks.append(
                "SNMP allowaccess bilgisi okunamadı: "
                f"{expected_snmp_interface}"
            )

    if (
        expected_snmp_global
        or expected_snmp_access
        or expected_snmp_community
    ):
        try:
            snmp_client = SNMPClient(
                ip=str(
                    connection.host
                ),
                community=str(
                    device.get(
                        "SNMP_Community",
                        "public",
                    )
                ).strip(),
            )

            snmp_hostname = snmp_client.get(
                "1.3.6.1.2.1.1.5.0"
            )

            successful_checks.append(
                "SNMP GET doğrulandı: "
                f"{snmp_hostname}"
            )

        except SNMPError as error:
            failed_checks.append(
                "SNMP GET doğrulanamadı: "
                f"{error}"
            )

    # FortiGate SSH / allowaccess doğrulaması
    if expected_ssh_interface:

        interface_output = (
            connection.send_command(
                "show system interface",
                   read_timeout=120,
            )
        )

        interface_pattern = (
            rf'(?is)edit\s+"?'
            rf'{re.escape(expected_ssh_interface)}'
            rf'"?.*?'
            rf'set allowaccess\s+([^\r\n]+)'
            rf'.*?next'
        )

        interface_match = re.search(
            interface_pattern,
            interface_output,
        )

        if not interface_match:

           failed_checks.append(
                f"FortiGate arayüzü "
                f"doğrulanamadı: "
                f"{expected_ssh_interface}"
            )

        else:

            actual_allowaccess = (
                interface_match
                .group(1)
                .lower()
                .split()
            )

            if "ssh" in actual_allowaccess:

                successful_checks.append(
                    f"SSH erişimi doğrulandı: "
                    f"{expected_ssh_interface}"
                )

            else:

                failed_checks.append(
                    f"SSH erişimi doğrulanamadı: "
                    f"{expected_ssh_interface}"
                )

    # Hostname operasyonu değilse
    # mevcut VLAN doğrulamasına bırak
    if (
        not expected_hostname
        and not expected_ssh_interface
        and not expected_snmp_community
        and not expected_snmp_global
        and not expected_snmp_access
        and not expected_snmp_interface
    ):

        vlan_ids = extract_vlan_ids(
            commands
        )

        return verify_vlan_config(
            connection,
            "fortigate",
            vlan_ids,
        )

    if failed_checks:

        return {
            "status": "FAILED",
            "message": "; ".join(
                failed_checks
            ),
            "successful_checks":
                successful_checks,
            "failed_checks":
                failed_checks,
        }

    return {
        "status": "SUCCESS",
        "message": "; ".join(
            successful_checks
        ),
        "successful_checks":
            successful_checks,
        "failed_checks": [],
    }

def verify_vlan_config(
    connection,
    vendor: str,
    vlan_ids: list[int],
) -> dict:
    if not vlan_ids:
        return {
            "status": "SKIPPED",
            "message": "Doğrulanacak VLAN bulunamadı.",
        }

    verify_commands = {
        "huawei": "display vlan",
        "fortigate": "show system interface",
    }

    output = connection.send_command(
        verify_commands[vendor],
        read_timeout=60,
    )

    missing = []

    for vlan_id in vlan_ids:
        if vendor == "huawei":
            pattern = rf"(?m)^\s*{vlan_id}\s+"
        else:
            pattern = rf"(?i)set vlanid\s+{vlan_id}\b"

        if not re.search(pattern, output):
            missing.append(vlan_id)

    if missing:
        return {
            "status": "FAILED",
            "message": f"Doğrulanamayan VLAN: {missing}",
        }

    return {
        "status": "SUCCESS",
        "message": f"VLAN doğrulandı: {vlan_ids}",
    }


def verify_config(
    device: dict,
    commands: list[str],
    force_failure: bool = False,
) -> dict:
    if force_failure:
        return {
            "status": "FAILED",
            "message": (
                "TEST: Doğrulama bilinçli olarak "
                "başarısız yapıldı."
            ),
        }

    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    hostname = device.get(
        "Hostname",
        "Bilinmeyen cihaz",
    )

    supported_vendors = {
        "cisco",
        "huawei",
        "fortigate",
    }

    if vendor not in supported_vendors:
        raise ValueError(
            f"Doğrulama desteklenmiyor: {vendor}"
        )

    connection = None

    try:
        print(f"{hostname} doğrulanıyor...")

        connection = ConnectHandler(
            **build_connection_params(device)
        )

        if vendor == "cisco":
            return verify_cisco_config(
                connection,
                commands,
            )

        if vendor == "huawei":
            return verify_huawei_config(
                connection,
                commands,
            )

        if vendor == "fortigate":
            return verify_fortigate_config(
                connection,
                commands,
                device,
            )

        vlan_ids = extract_vlan_ids(commands)

        return verify_vlan_config(
            connection,
            vendor,
            vlan_ids,
        )

    finally:
        if connection:
            connection.disconnect()