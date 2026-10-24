"""cihazın durumunu okur
Cihazın deployment öncesi ve sonrası durumunu topluyor."""
import re

from netmiko import ConnectHandler

from automation.devops.deploy.vendor_deployer import build_connection_params


def extract_cisco_state(connection) -> dict:
    hostname_output = connection.send_command(
        "show running-config | include ^hostname",
        read_timeout=60,
    )

    hostname_match = re.search(
        r"(?mi)^hostname\s+(\S+)\s*$",
        hostname_output,
    )

    current_hostname = (
        hostname_match.group(1)
       if hostname_match
        else ""
    )

    domain_output = connection.send_command(
        "show running-config | include ^ip domain",
        read_timeout=60,
    )

    ssh_output = connection.send_command(
        "show ip ssh",
        read_timeout=60,
    )

    domain_match = re.search(
        r"(?mi)^ip domain(?:-|\s+)name\s+(\S+)\s*$",
        domain_output,
    )

    ssh_version_match = re.search(
        r"(?mi)^SSH Enabled\s*-\s*version\s+([0-9.]+)",
        ssh_output,
    )

    current_domain_name = (
        domain_match.group(1)
        if domain_match
        else ""
    )

    current_ssh_version = (
        ssh_version_match.group(1)
        if ssh_version_match
        else ""
    )

    current_ssh_version = (
        ssh_version_match.group(1)
        if ssh_version_match
        else ""
    )

    snmp_output = connection.send_command(
        "show running-config | include ^snmp-server community",
        read_timeout=60,
    )

    snmp_communities = []

    for match in re.finditer(
        r"(?mi)^snmp-server community\s+(\S+)",
        snmp_output,
    ):
        community = match.group(1)

        if community not in snmp_communities:
            snmp_communities.append(
                community
            )

    vlan_output = connection.send_command(
        "show vlan brief",
        read_timeout=60,
    )

    vlans = []
    vlan_ids = []

    for raw_line in vlan_output.splitlines():
        line = raw_line.strip()

        match = re.match(
            r"^(\d+)\s+(\S+)\s+(\S+)",
            line,
        )

        if not match:
            continue

        vlan_id = int(
            match.group(1)
        )

        vlan_name = (
            match.group(2)
        )

        vlan_status = (
            match.group(3)
        )

        if vlan_id not in vlan_ids:
            vlan_ids.append(
                vlan_id
            )

        vlans.append(
            {
                "id":
                    vlan_id,

                "name":
                    vlan_name,

                "status":
                    vlan_status,
            }
        )

    return {
        "hostname":
            current_hostname,

        "vlan_ids":
            sorted(vlan_ids),

        "vlans":
            sorted(
                vlans,
                key=lambda item:
                    item["id"],
            ),

        "domain_name":
            current_domain_name,

        "ssh_version":
            current_ssh_version,

        "snmp_communities":
            snmp_communities,

        }

def extract_huawei_state(connection) -> dict:
    vlan_output = connection.send_command(
        "display vlan",
        read_timeout=60,
    )

    hostname_output = connection.send_command(
        "display current-configuration | include sysname",
        read_timeout=60,
    )

    current_config = connection.send_command(
        (
            "display current-configuration "
            "| include stelnet server enable|snmp-agent community"
        ),
        read_timeout=60,
    )
    hostname_match = re.search(
        r"(?mi)^\s*sysname\s+(\S+)\s*$",
        hostname_output,
    )

    current_hostname = (
        hostname_match.group(1)
        if hostname_match
        else ""
    )

    vlan_ids = []

    for match in re.finditer(
        r"(?m)^\s*(\d+)\s+",
        vlan_output,
    ):
        vlan_id = int(match.group(1))

        if vlan_id not in vlan_ids:
            vlan_ids.append(vlan_id)

    stelnet_enabled = bool(
        re.search(
            r"(?mi)^stelnet server enable\s*$",
            current_config,
        )
    )

    snmp_read_community_exists = bool(
        re.search(
            r"(?mi)^snmp-agent community read\s+",
            current_config,
        )
    )

    snmp_read_communities = []

    for match in re.finditer(
        r"(?mi)^snmp-agent community read\s+(?:cipher\s+)?(\S+)",
        current_config,
    ):
        community = match.group(1)

        if community not in snmp_read_communities:
            snmp_read_communities.append(
                community
            )

    return {
        "hostname": current_hostname,
        "vlans": sorted(vlan_ids),
        "stelnet_enabled": stelnet_enabled,
        "snmp_read_community_exists": snmp_read_community_exists,
        "snmp_read_communities": snmp_read_communities,
    }


def extract_fortigate_state(connection) -> dict:
    interface_output = connection.send_command(
        "show system interface",
        read_timeout=120,
    )
    hostname_output = connection.send_command(
        "get system status",
        read_timeout=60,
    )
    snmp_output = connection.send_command(
        "show system snmp community",
        read_timeout=60,
    )
    snmp_sysinfo_output = connection.send_command(
        "show full-configuration system snmp sysinfo",
        read_timeout=60,
    )

    hostname_match = re.search(
        r"(?mi)^Hostname:\s*(\S+)\s*$",
        hostname_output,
    )

    current_hostname = (
        hostname_match.group(1)
        if hostname_match
        else ""
    )

    snmp_status_match = re.search(
        r"(?mi)^\s*set status\s+(\S+)\s*$",
        snmp_sysinfo_output,
    )

    snmp_enabled = (
        snmp_status_match is not None
        and snmp_status_match.group(1).lower()
        == "enable"
    )

    snmp_communities = []
    snmp_community_entries = []

    current_snmp_id = None
    current_snmp_name = None
    current_snmp_enabled = True

    for raw_line in snmp_output.splitlines():

        line = raw_line.strip()

        edit_match = re.match(
            r"^edit\s+(\d+)$",
            line,
            re.IGNORECASE,
        )

        if edit_match:
            current_snmp_id = int(
                edit_match.group(1)
            )
            current_snmp_name = None
            current_snmp_enabled = True
            continue

        name_match = re.match(
            r'^set name\s+"?([^"]+)"?$',
            line,
            re.IGNORECASE,
        )

        if name_match:
            current_snmp_name = (
                name_match.group(1)
            )
            continue

        status_match = re.match(
            r"^set status\s+(\S+)$",
            line,
            re.IGNORECASE,
        )

        if status_match:
            current_snmp_enabled = (
                status_match.group(1)
                .lower()
                == "enable"
            )
            continue

        if (
            line == "next"
            and current_snmp_id is not None
        ):

            if (
                current_snmp_name
                and current_snmp_enabled
            ):
                snmp_communities.append(
                    current_snmp_name
            )

                snmp_community_entries.append(
                    {
                        "id":
                            current_snmp_id,

                        "name":
                            current_snmp_name,
                    }
                )

            current_snmp_id = None
            current_snmp_name = None
            current_snmp_enabled = True

    interfaces = []
    vlan_interfaces = []

    current_interface = None
    current_vlan_id = None
    current_parent_interface = None
    current_allowaccess = []

    ssh_enabled = False
    ssh_interfaces = []
    allowaccess_by_interface = {}

    for raw_line in interface_output.splitlines():
        line = raw_line.strip()

        edit_match = re.match(
            r'^edit\s+"?([^"]+)"?$',
            line,
            re.IGNORECASE,
        )

        if edit_match:
            current_interface = edit_match.group(1)
            current_vlan_id = None
            current_parent_interface = None
            current_allowaccess = []

            if current_interface not in interfaces:
                interfaces.append(current_interface)

            continue

        vlan_match = re.match(
            r"^set vlanid\s+(\d+)$",
            line,
            re.IGNORECASE,
        )

        if vlan_match and current_interface:
            current_vlan_id = int(vlan_match.group(1))
            continue

        parent_match = re.match(
            r'^set interface\s+"?([^"]+)"?$',
            line,
            re.IGNORECASE,
        )

        if parent_match and current_interface:
            current_parent_interface = parent_match.group(1)
            continue

        allowaccess_match = re.match(
            r"^set allowaccess\s+(.+)$",
            line,
            re.IGNORECASE,
        )

        if allowaccess_match and current_interface:

            current_allowaccess = (
                allowaccess_match
                .group(1)
                .lower()
                .split()
            )
            allowaccess_by_interface[
                current_interface
            ] = list(
                current_allowaccess
            )

            if "ssh" in current_allowaccess:
                ssh_enabled = True

                if current_interface not in ssh_interfaces:
                    ssh_interfaces.append(
                        current_interface
                    )

            continue

        if line == "next" and current_interface:
            if current_vlan_id is not None:
                vlan_interfaces.append(
                    {
                        "name": current_interface,
                        "vlan_id": current_vlan_id,
                        "parent_interface": current_parent_interface,
                    }
                )

            current_interface = None
            current_vlan_id = None
            current_parent_interface = None

    return {
        "hostname": current_hostname,
        "interfaces": sorted(interfaces),
        "vlan_interfaces": vlan_interfaces,
        "ssh_enabled": ssh_enabled,
        "ssh_interfaces": sorted(ssh_interfaces),
        "allowaccess_by_interface":allowaccess_by_interface,
        "snmp_communities": snmp_communities,
        "snmp_community_entries": snmp_community_entries,
        "snmp_enabled":snmp_enabled,
        }


def capture_device_state(device: dict) -> dict:
    hostname = device.get("Hostname", "Bilinmeyen cihaz")
    vendor = str(device.get("Vendor", "")).strip().lower()

    connection_params = build_connection_params(device)
    connection = None

    try:
        print(f"{hostname} mevcut durumu okunuyor...")

        connection = ConnectHandler(**connection_params)

        if vendor == "cisco":
            state = extract_cisco_state(connection)

        elif vendor == "huawei":
            state = extract_huawei_state(connection)

        elif vendor == "fortigate":
            state = extract_fortigate_state(connection)

        else:
            raise ValueError(
                f"State collector desteklenmeyen vendor: {vendor}"
            )

        return {
            "device_name": hostname,
            "vendor": vendor,
            "state": state,
        }

    finally:
        if connection:
            connection.disconnect()
