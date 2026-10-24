import re


def parse_fortigate_version(output):
    """
    Version: FortiGate-VM64-HV v7.6.7,build3704,260601 (GA.M)
    """
    match = re.search(r"\bv(\d+(?:\.\d+)+)", output, re.IGNORECASE)

    if match:
        return match.group(1)

    return "Bulunamadı"


def parse_fortigate_model(output):
    """
    Version: FortiGate-VM64-HV v7.6.7,build3704,260601 (GA.M)
    """
    match = re.search(
        r"^Version:\s+(\S+)\s+v\d",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1)

    return "Bulunamadı"


def parse_fortigate_build(output):
    """
    Örnek:
    Version: FortiGate-VM64-HV v7.6.7,build3704,260601 (GA.M)
    """
    match = re.search(r"\bbuild(\d+)", output, re.IGNORECASE)

    if match:
        return match.group(1)

    return "Bulunamadı"


def parse_fortigate_hostname(output):
    match = re.search(
        r"^Hostname:\s*(.+)$",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return "Bulunamadı"


def parse_fortigate_serial_number(output):
    match = re.search(
        r"^Serial-Number:\s*(\S+)",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1)

    return "Bulunamadı"


def parse_fortigate_license_status(output):
    match = re.search(
        r"^License Status:\s*(.+)$",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return "Bulunamadı"


def parse_fortigate_operation_mode(output):
    match = re.search(
        r"^Operation Mode:\s*(.+)$",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return "Bulunamadı"


def parse_fortigate_ha_mode(output):
    match = re.search(
        r"^Current HA mode:\s*(.+)$",
        output,
        re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return "Bulunamadı"

def parse_fortigate_cpu(output):
    """
    Örnek:
    CPU states: 2% user 1% system ... 97% idle
    Toplam CPU kullanımı = 100 - idle
    """
    match = re.search(r"CPU states:.*?(\d+)% idle", output, re.IGNORECASE)

    if match:
        idle_percent = int(match.group(1))
        return 100 - idle_percent

    return None


def parse_fortigate_memory(output):
    """
    Örnek:
    Memory: 1909708k total, 962788k used (50.4%)
    """
    match = re.search(
        r"Memory:.*?used\s+\(([\d.]+)%\)",
        output,
        re.IGNORECASE
    )

    if match:
        return float(match.group(1))

    return None


def parse_fortigate_uptime(output):
    """
    Örnek:
    Uptime: 0 days, 5 hours, 29 minutes
    """
    match = re.search(
        r"Uptime:\s*(\d+)\s+days?,\s*(\d+)\s+hours?,\s*(\d+)\s+minutes?",
        output,
        re.IGNORECASE
    )

    if match:
        days = int(match.group(1))
        hours = int(match.group(2))
        minutes = int(match.group(3))

        return {
            "days": days,
            "hours": hours,
            "minutes": minutes
        }

    return None

def parse_fortigate_interfaces(output):
    interfaces = []

    if not output or not isinstance(output, str):
        return {
            "total": 0,
            "up": 0,
            "down": 0,
            "other": 0,
            "details": []
        }

    # Gerçek port bloklarını yakalar:
    # ==[port1]
    port_blocks = re.split(
        r"(?=^\s*==\[[^\]]+\])",
        output,
        flags=re.MULTILINE
    )

    for block in port_blocks:
        port_match = re.search(
            r"^\s*==\[([^\]]+)\]",
            block,
            re.MULTILINE
        )

        if not port_match:
            continue

        port = port_match.group(1).strip()

        # onboard gibi grup başlıklarını atla
        if port.lower() == "onboard":
            continue

        mode_match = re.search(
            r"^\s*mode:\s*(.+)$",
            block,
            re.MULTILINE | re.IGNORECASE
        )

        ip_match = re.search(
            r"^\s*ip:\s*(\S+)",
            block,
            re.MULTILINE | re.IGNORECASE
        )

        status_match = re.search(
            r"^\s*status:\s*(\S+)",
            block,
            re.MULTILINE | re.IGNORECASE
        )

        speed_match = re.search(
            r"^\s*speed:\s*([^(]+)",
            block,
            re.MULTILINE | re.IGNORECASE
        )

        duplex_match = re.search(
            r"Duplex:\s*([^)]+)",
            block,
            re.IGNORECASE
        )

        raw_status = (
            status_match.group(1).strip().lower()
            if status_match
            else "unknown"
        )

        if raw_status == "up":
            status = "up"
        elif raw_status == "down":
            status = "down"
        else:
            status = "other"

        interfaces.append({
            "port": port,
            "name": None,
            "status": status,
            "raw_status": raw_status,
            "ip_address": (
                ip_match.group(1).strip()
                if ip_match
                else None
            ),
            "mode": (
                mode_match.group(1).strip()
                if mode_match
                else None
            ),
            "vlan": None,
            "duplex": (
                duplex_match.group(1).strip().lower()
                if duplex_match
                else None
            ),
            "speed": (
                speed_match.group(1).strip()
                if speed_match
                else None
            ),
            "type": "physical"
        })

    up_count = sum(
        1 for interface in interfaces
        if interface["status"] == "up"
    )

    down_count = sum(
        1 for interface in interfaces
        if interface["status"] == "down"
    )

    other_count = sum(
        1 for interface in interfaces
        if interface["status"] == "other"
    )

    return {
        "total": len(interfaces),
        "up": up_count,
        "down": down_count,
        "other": other_count,
        "details": interfaces
    }