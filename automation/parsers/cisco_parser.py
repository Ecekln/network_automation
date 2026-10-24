import re

def parse_cisco_version(output):
    """
    Cisco show version çıktısından OS sürümünü döndürür.
    """
    match = re.search(r"Version\s+([\d\.]+)", output)
    if match:
        return match.group(1)
    return "Bulunamadı"

def parse_cisco_cpu(output):
    """
    Cisco show processes cpu çıktısından CPU kullanım yüzdesini döndürür.
    """
    match = re.search(r"CPU utilization for five seconds:\s*(\d+)%", output)
    if match:
        return int(match.group(1))
    return None

def parse_cisco_memory(output):
    """
    Cisco show memory statistics çıktısından bellek kullanım yüzdesini döndürür.
    """
    match = re.search(r"Processor\s+\S+\s+(\d+)\s+(\d+)\s+(\d+)", output)
    if match:
        total_memory = int(match.group(1))
        used_memory = int(match.group(2))
        memory_percent = (used_memory / total_memory) * 100
        return round(memory_percent, 2)
    return None

def parse_cisco_interfaces(output):
    """
    TextFSM ile listeye dönüştürülmüş 'show interfaces status'
    çıktısını özet ve port detaylarıyla birlikte döndürür.
    """
    if not isinstance(output, list):
        return {}

    interface_details = []
    up_count = 0
    down_count = 0
    other_count = 0

    for interface in output:
        raw_status = str(interface.get("status", "")).strip().lower()

        if raw_status == "connected":
            normalized_status = "up"
            up_count += 1

        elif raw_status in {
            "notconnect",
            "disabled",
            "err-disabled",
            "inactive"
        }:
            normalized_status = "down"
            down_count += 1

        else:
            normalized_status = raw_status or "unknown"
            other_count += 1

        port_detail = {
            "port": interface.get("port"),
            "name": interface.get("name") or None,
            "status": normalized_status,
            "raw_status": raw_status or None,
            "vlan": (
                interface.get("vlan_id")
                or interface.get("vlan")
                or None
            ),
            "duplex": interface.get("duplex") or None,
            "speed": interface.get("speed") or None,
            "type": interface.get("type") or None
        }

        interface_details.append(port_detail)

    return {
        "total": len(interface_details),
        "up": up_count,
        "down": down_count,
        "other": other_count,
        "details": interface_details
    }