import os
from jinja2 import Environment, FileSystemLoader
from automation.utils.excel_reader import read_devices
from automation.devops.config.input_validator import (
    validate_devices,
    validate_automation_request,
)


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(__file__)
    )
)

TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
EXCEL_PATH = os.path.join(BASE_DIR, "devices", "configurations.xlsx")
OUTPUT_DIR = os.path.join(BASE_DIR, "output", "generated_configs")


def get_template_name(vendor: str) -> str:
    vendor = vendor.strip().lower()

    templates = {
        "cisco": "cisco.j2",
        "huawei": "huawei.j2",
        "fortigate": "fortigate.j2",
    }

    if vendor not in templates:
        raise ValueError(f"Desteklenmeyen vendor: {vendor}")

    return templates[vendor]


def generate_config(device: dict) -> str:
    environment = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template_name = get_template_name(device["Vendor"])
    template = environment.get_template(template_name)

    return template.render(
    ip_address=device.get("IP_Address"),
    vendor=device.get("Vendor"),
    hostname=device.get("Hostname"),
    username=device.get("Username"),
    password=device.get("Password"),
    vlan_id=device.get("VLAN_ID"),
    vlan_name=device.get("VLAN_Name"),

    new_hostname=device.get(
       "New_Hostname",
        device.get(
            "Hostname",
           "",
        ),
    ),

    parent_interface=device.get(
        "Parent_Interface",
        "",
    ),

    vdom=device.get(
        "VDOM",
        "",
    ),

    apply_hostname=str(
        device.get("Apply_Hostname", "FALSE")
    ).strip().upper(),

    ssh_enable=str(
        device.get("SSH_Enable", "FALSE")
    ).strip().upper(),

    snmp_enable=str(
        device.get("SNMP_Enable", "FALSE")
    ).strip().upper(),

    syslog_enable=str(
        device.get("Syslog_Enable", "FALSE")
    ).strip().upper(),

    domain_name=str(
        device.get("Domain_Name", "")
    ).strip(),

    snmp_community=str(
        device.get("SNMP_Community", "")
    ).strip(),

    syslog_server=str(
        device.get("Syslog_server", "")
    ).strip(),
    
)

def generate_config_from_intent(
    device: dict,
    request: dict,
) -> str:
    """
    Dashboard veya API üzerinden gelen automation intent'ini
    doğrular ve vendor'a uygun konfigürasyon üretir.
    """

    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    validated = validate_automation_request(
        request=request,
        vendor=vendor,
    )

    operation = validated["operation"]

    context = {
        "ip_address":
            device.get("IP_Address"),

        "vendor":
            device.get("Vendor"),

        "hostname":
            device.get("Hostname"),

        "username":
            device.get("Username"),

        "password":
            device.get("Password"),

        "vlan_id":
            None,

        "vlan_name":
            "",

        "apply_hostname":
            "FALSE",

        "new_hostname":
            "",

        "ssh_enable":
            "FALSE",

        "snmp_enable":
            "FALSE",

        "syslog_enable":
            "FALSE",

        "domain_name":
            "",

        "snmp_community":
            "",

        "syslog_server":
            "",

        "parent_interface":
            "",

        "vdom":
            "",

        "snmp_id": "",
    }


    if operation == "create_vlan":

        context["vlan_id"] = (
            validated["vlan_id"]
        )

        context["vlan_name"] = (
            validated.get(
                "vlan_name",
                "",
            )
        )

        if vendor == "fortigate":

            context["snmp_id"] = (
                request.get(
                    "snmp_id",
                    ""
                )
            )

            context["snmp_interface"] = (
                request.get(
                    "snmp_interface",
                    ""
                )
            )

            context["snmp_allowaccess"] = (
                request.get(
                    "snmp_allowaccess",
                    ""
                )
            )


    elif operation == "change_hostname":

        context["apply_hostname"] = "TRUE"

        context["new_hostname"] = (
            validated["new_hostname"]
        )


    elif operation == "enable_ssh":

        context["ssh_enable"] = "TRUE"

        context["domain_name"] = (
            validated.get(
                "domain_name",
                "",
            )
        )

        if vendor == "fortigate":

            context["ssh_interface"] = (
                validated.get(
                    "parent_interface",
                    ""
                )
            )
            context["ssh_allowaccess"] = (
                request.get(
                    "ssh_allowaccess",
                    ""
                )
            )

    elif operation == "configure_snmp":

        context["snmp_enable"] = "TRUE"

        context["snmp_community"] = (
            validated[
                "snmp_community"
            ]
        )
        if vendor == "fortigate":

            context["snmp_id"] = (
                request.get(
                    "snmp_id",
                    ""
                )
            )

            context["snmp_interface"] = (
                request.get(
                    "snmp_interface",
                    ""
                )
            )

            context["snmp_allowaccess"] = (
                request.get(
                    "snmp_allowaccess",
                    ""
                )
            )

            context["snmp_global_enable"] = (
                request.get(
                    "snmp_global_enable",
                    ""
                )
            )


    elif operation == "configure_syslog":

        context["syslog_enable"] = "TRUE"

        context["syslog_server"] = (
            validated[
                "syslog_server"
            ]
        )


    environment = Environment(
        loader=FileSystemLoader(
            TEMPLATE_DIR
        ),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template_name = (
        get_template_name(
            device["Vendor"]
        )
    )

    template = (
        environment.get_template(
            template_name
        )
    )

    config = template.render(
        **context
    )

    config = config.strip()

    if not config:
        raise ValueError(
            "Automation intent boş "
            "konfigürasyon üretti."
        )

    return config

def save_config(hostname: str, config: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    file_path = os.path.join(
        OUTPUT_DIR,
        f"{hostname}_config.txt",
    )

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(config.strip() + "\n")

    return file_path


def main():
    devices = read_devices(EXCEL_PATH)
    devices = validate_devices(devices)

    for device in devices:
        try:
            hostname = device.get("Hostname")
            vendor = device.get("Vendor")

            if not hostname or not vendor:
                print("Hostname veya Vendor eksik. Satır atlandı.")
                continue

            config = generate_config(device)
            file_path = save_config(hostname, config)

            print(f"{hostname} için konfigürasyon oluşturuldu.")
            print(f"Dosya: {file_path}")
            print("-" * 50)

        except Exception as error:
            print(
                f"{device.get('Hostname', 'Bilinmeyen cihaz')} "
                f"için hata: {error}"
            )


if __name__ == "__main__":
    main()