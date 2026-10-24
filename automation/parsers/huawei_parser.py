import re

def parse_huawei_version(output):
    """
    Huawei display version çıktısından VRP OS sürümünü döndürür.
    Örnek satır: Huawei Versatile Routing Platform Software
    VRP (R) software, Version 5.170 (AR2200 V200R007C00SPC600)
    """
    match = re.search(r"Version\s+([\w\.]+)", output)
    if match:
        return match.group(1)
    return "Bulunamadı"

def parse_huawei_cpu(output):
    """
    Huawei display cpu-usage çıktısından sistem CPU kullanım yüzdesini döndürür.
    Örnek satır: CPU Usage Stat. System CPU Usage: 8%
    yada CPU Usage :  8%
    """
    match = re.search(r"CPU\s+Usage\s*(?:Stat\.\s*System\s*CPU\s*Usage)?\s*:\s*(\d+)%", output, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None

def parse_huawei_memory(output):
    """
    Huawei display memory-usage çıktısından bellek kullanım yüzdesini döndürür.
    Örnek satır: Memory Using Percentage Is: 42%
    yada Memory usage: 42%
    """
    match = re.search(r"Memory\s+(?:Using\s+Percentage\s+Is|Usage)\s*:\s*(\d+)%", output, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def parse_huawei_interfaces(output):
    

    if not isinstance(output, str):
        return {}

    details = []
    up_count = 0
    down_count = 0
    other_count = 0

    for line in output.splitlines():
        line = line.strip()

        if not line:
            continue

        # Başlık ve ayırıcı satırlarını atla
        if line.lower().startswith("interface"):
            continue

        if line.startswith("-"):
            continue

        parts = re.split(r"\s+", line)

        if len(parts) < 3:
            continue

        port = parts[0]

        if port.startswith("*"):
            continue
        
        physical_status = parts[1].lower()
        protocol_status = parts[2].lower()

        # Interface satırı olmayan metinleri atla
        if physical_status not in {
            "up",
            "down",
            "*down",
            "administratively",
            "administratively-down"
        }:
            continue

        if physical_status == "up" and protocol_status == "up":
            normalized_status = "up"
            up_count += 1

        elif physical_status in {
            "down",
            "*down",
            "administratively",
            "administratively-down"
        }:
            normalized_status = "down"
            down_count += 1

        else:
            normalized_status = "other"
            other_count += 1

        ip_address = None
        description = None

        # Kalan sütunlarda IP adresi arıyoruz
        for value in parts[3:]:
            if re.match(
                r"^\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?$",
                value
            ):
                ip_address = value
                break

        # Huawei çıktısında açıklama varsa son sütunlarda bulunabilir
        if len(parts) > 4:
            remaining_values = [
                value
                for value in parts[3:]
                if value != ip_address
            ]

            if remaining_values:
                description = " ".join(remaining_values)

        details.append({
            "port": port,
            "name": description,
            "status": normalized_status,
            "raw_status": {
                "physical": physical_status,
                "protocol": protocol_status
            },
            "ip_address": ip_address,
            "vlan": None,
            "duplex": None,
            "speed": None,
            "type": None
        })

    return {
        "total": len(details),
        "up": up_count,
        "down": down_count,
        "other": other_count,
        "details": details
    }