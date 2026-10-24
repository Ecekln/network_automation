from automation.devops.config.input_validator import (
    validate_automation_request,
)


def build_vlan_change_plan(
    device: dict,
    current_state: dict,
    request: dict,
) -> dict:
    """
    Gerçek cihazdaki VLAN state ile
    kullanıcının istediği VLAN state'i karşılaştırır.
    """

    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    validated = validate_automation_request(
        request=request,
        vendor=vendor,
    )

    vlan_id = validated["vlan_id"]

    desired_name = validated.get(
        "vlan_name",
        "",
    )

    existing_vlans = (
        current_state.get(
            "vlans",
            []
        )
    )

    existing_vlan = None

    for vlan in existing_vlans:

        if isinstance(vlan, dict):

            if vlan.get("id") == vlan_id:
                existing_vlan = vlan
                break

        elif vlan == vlan_id:

            existing_vlan = {
                "id": vlan_id,
                "name": "",
            }

            break


    if existing_vlan is None:

        return {
            "operation": "create_vlan",

            "action": "CREATE",

            "change_required": True,

            "current": None,

            "desired": {
                "id": vlan_id,
                "name": desired_name,
            },

            "message": (
                f"VLAN {vlan_id} cihazda bulunmuyor. "
                "Oluşturulması gerekiyor."
            ),
        }


    current_name = str(
        existing_vlan.get(
            "name",
            ""
        )
    ).strip()


    if (
        desired_name
        and current_name
        and current_name != desired_name
    ):

        return {
            "operation": "create_vlan",

            "action": "MODIFY",

            "change_required": True,

            "current": {
                "id": vlan_id,
                "name": current_name,
            },

            "desired": {
                "id": vlan_id,
                "name": desired_name,
            },

            "message": (
                f"VLAN {vlan_id} mevcut ancak "
                f"adı farklı: {current_name} → {desired_name}"
            ),
        }


    return {
        "operation": "create_vlan",

        "action": "NO_CHANGE",

        "change_required": False,

        "current": {
            "id": vlan_id,
            "name": current_name,
        },

        "desired": {
            "id": vlan_id,
            "name": desired_name,
        },

        "message": (
            f"VLAN {vlan_id} cihazda zaten mevcut. "
            "Değişiklik gerekmiyor."
        ),
    }

def build_hostname_change_plan(
    device: dict,
    current_state: dict,
    request: dict,
) -> dict:

    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    validated = validate_automation_request(
        request=request,
        vendor=vendor,
    )

    current_hostname = str(
        current_state.get(
            "hostname",
            ""
        )
    ).strip()

    desired_hostname = str(
        validated["new_hostname"]
    ).strip()

    if current_hostname == desired_hostname:

        return {
            "operation":
                "change_hostname",

            "action":
                "NO_CHANGE",

            "change_required":
                False,

            "current":
                {
                    "hostname":
                        current_hostname,
                },

            "desired":
                {
                    "hostname":
                        desired_hostname,
                },

            "message":
                (
                    f"Hostname zaten "
                    f"{current_hostname}. "
                    "Değişiklik gerekmiyor."
                ),
        }

    return {
        "operation":
            "change_hostname",

        "action":
            "MODIFY",

        "change_required":
            True,

        "current":
            {
                "hostname":
                    current_hostname,
            },

        "desired":
            {
                "hostname":
                    desired_hostname,
            },

        "message":
            (
                f"Hostname değiştirilecek: "
                f"{current_hostname} → "
                f"{desired_hostname}"
            ),
    }

def build_ssh_change_plan(
    device: dict,
    current_state: dict,
    request: dict,
) -> dict:

    vendor = str(
        device.get("Vendor", "")
    ).strip().lower()

    validated = validate_automation_request(
        request=request,
        vendor=vendor,
    )

    if vendor == "cisco":

        ssh_version = str(
            current_state.get(
                "ssh_version",
                ""
            )
        ).strip()

        current_domain = str(
            current_state.get(
                "domain_name",
                ""
            )
        ).strip()

        desired_domain = str(
            validated.get(
                "domain_name",
                ""
            )
        ).strip()

        ssh_enabled = (
            ssh_version in {
                "2",
                "2.0",
            }
        )

        domain_ok = (
            not desired_domain
            or current_domain == desired_domain
        )

        if ssh_enabled and domain_ok:

            return {
                "operation":
                    "enable_ssh",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "ssh_version":
                        ssh_version,

                    "domain_name":
                        current_domain,
                },

                "desired": {
                    "ssh_version":
                        "2",

                    "domain_name":
                        desired_domain,
                },

                "message":
                    (
                        "SSH version 2 zaten aktif. "
                        "Değişiklik gerekmiyor."
                    ),
            }

        return {
            "operation":
                "enable_ssh",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "ssh_version":
                    ssh_version,

                "domain_name":
                    current_domain,
            },

            "desired": {
                "ssh_version":
                    "2",

                "domain_name":
                    desired_domain,
            },

            "message":
                "Cisco SSH ayarları güncellenecek.",
        }


    if vendor == "huawei":

        stelnet_enabled = bool(
            current_state.get(
                "stelnet_enabled",
                False
            )
        )

        if stelnet_enabled:

            return {
                "operation":
                    "enable_ssh",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "stelnet_enabled":
                        True,
                },

                "desired": {
                    "stelnet_enabled":
                        True,
                },

                "message":
                    (
                        "Huawei Stelnet servisi zaten aktif. "
                        "Değişiklik gerekmiyor."
                    ),
            }

        return {
            "operation":
                "enable_ssh",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "stelnet_enabled":
                    False,
            },

            "desired": {
                "stelnet_enabled":
                    True,
            },

            "message":
                "Huawei Stelnet servisi etkinleştirilecek.",
        }

    if vendor == "fortigate":

        target_interface = str(
            validated.get(
                "parent_interface",  ""
            )
        ).strip()

        allowaccess_by_interface = (
            current_state.get(
                "allowaccess_by_interface",
                {}
            )
        )

        current_allowaccess = list(
            allowaccess_by_interface.get(
                target_interface,
                []
            )
        )

        ssh_enabled = (
            "ssh" in current_allowaccess
        )

        if ssh_enabled:

            return {
                "operation":
                    "enable_ssh",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "interface":
                        target_interface,

                    "allowaccess":
                        current_allowaccess,

                    "ssh_enabled":
                        True,
                },

                 "desired": {
                    "interface":
                        target_interface,

                    "allowaccess":
                        current_allowaccess,

                    "ssh_enabled":
                        True,
                },

                "message":
                    (
                        f"FortiGate {target_interface} "
                        "arayüzünde SSH erişimi zaten aktif. "
                        "Değişiklik gerekmiyor."
                    ),
            }

        desired_allowaccess = list(
            current_allowaccess
        )

        desired_allowaccess.append(
            "ssh"
        )

        return {
            "operation":
                "enable_ssh",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "interface":
                    target_interface,

                "allowaccess":
                    current_allowaccess,

                "ssh_enabled":
                    False,
            },

            "desired": {
                "interface":
                    target_interface,

                "allowaccess":
                    desired_allowaccess,

                "ssh_enabled":
                    True,
            },

             "message":
                (
                    f"FortiGate {target_interface} "
                    "arayüzünde SSH erişimi etkinleştirilecek."
                ),
        }


    raise ValueError(
        f"SSH change plan desteklenmeyen vendor: {vendor}"
    )

def build_snmp_change_plan(
    device: dict,
    current_state: dict,
    request: dict,
) -> dict:

    vendor = str(
        device.get(
            "Vendor",
            ""
        )
    ).strip().lower()

    validated = validate_automation_request(
        request=request,
        vendor=vendor,
    )

    desired_community = str(
        validated[
            "snmp_community"
        ]
    ).strip()


    # -----------------------------------------
    # CISCO
    # -----------------------------------------
    if vendor == "cisco":

        current_communities = list(
            current_state.get(
                "snmp_communities",
                [],
            )
        )

        if desired_community in current_communities:

            return {
                "operation":
                    "configure_snmp",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "snmp_communities":
                        current_communities,
                },

                "desired": {
                    "snmp_community":
                        desired_community,
                },

                "message":
                    (
                        f"SNMP community "
                        f"{desired_community} "
                        "Cisco cihazında zaten mevcut. "
                        "Değişiklik gerekmiyor."
                    ),
            }

        return {
            "operation":
                "configure_snmp",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "snmp_communities":
                    current_communities,
            },

            "desired": {
                "snmp_community":
                    desired_community,
            },

            "message":
                (
                    f"SNMP community "
                    f"{desired_community} "
                    "Cisco cihazına eklenecek."
                ),
        }


    # -----------------------------------------
    # HUAWEI
    # -----------------------------------------
    if vendor == "huawei":

        community_exists = bool(
            current_state.get(
                "snmp_read_community_exists",
                False,
            )
        )

        if community_exists:

            return {
                "operation":
                    "configure_snmp",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "snmp_read_community_exists":
                        True,
                },

                "desired": {
                    "snmp_read_community_exists":
                        True,
                },

                "message":
                    (
                        "Huawei cihazında SNMP read "
                        "community zaten mevcut. "
                        "Community cihazda cipher "
                        "olarak saklandığı için değer "
                        "birebir karşılaştırılmıyor."
                    ),
            }

        return {
            "operation":
                "configure_snmp",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "snmp_read_community_exists":
                    False,
            },

            

            "message":
                (
                    "Huawei cihazında SNMP read "
                    "community oluşturulacak."
                ),
        }


    # -----------------------------------------
    # FORTIGATE
    # -----------------------------------------
    if vendor == "fortigate":

        current_communities = list(
            current_state.get(
                "snmp_communities",
                [],
            )
        )

        community_entries = list(
            current_state.get(
                "snmp_community_entries",
                [],
            )
        )

        interfaces = list(
            current_state.get(
                "interfaces",
                [],
            )
        )

        allowaccess_by_interface = (
            current_state.get(
                "allowaccess_by_interface",
                {}
            )
        )

        if "port1" in interfaces:
            target_interface = "port1"

        elif interfaces:
            target_interface = interfaces[0]

        else:
            raise ValueError(
                "FortiGate üzerinde SNMP için "
                "kullanılabilecek interface bulunamadı."
            )

        current_allowaccess = list(
            allowaccess_by_interface.get(
                target_interface,
                [],
            )
        )

        snmp_access_enabled = (
            "snmp" in current_allowaccess
        )

        snmp_enabled = bool(
            current_state.get(
                "snmp_enabled",
                False,
            )
        )

        community_exists = (
            desired_community
            in current_communities
        )

        used_ids = {
            int(entry.get("id"))
            for entry in community_entries
            if entry.get("id") is not None
        }

        next_snmp_id = 1

        while next_snmp_id in used_ids:
            next_snmp_id += 1

        if (
            community_exists
            and snmp_access_enabled
            and snmp_enabled
        ):
        

            return {
                "operation":
                    "configure_snmp",

                "action":
                    "NO_CHANGE",

                "change_required":
                    False,

                "current": {
                    "snmp_communities":
                        current_communities,

                    "interface":
                        target_interface,
  
                    "allowaccess":
                        current_allowaccess,

                    "snmp_enabled":
                        snmp_enabled,
                },

                "desired": {
                    "snmp_community":
                        desired_community,

                    "interface":
                        target_interface,

                    "allowaccess":
                        current_allowaccess,

                    "snmp_enabled":
                        True,
                },

                "message":
                    (
                        f"FortiGate SNMP ayarları güncellenecek. "
                        f"Community mevcut: {community_exists}, "
                        f"{target_interface} SNMP erişimi: "
                        f"{snmp_access_enabled}, "
                        f"global SNMP: {snmp_enabled}."
                    ),
            }

        desired_allowaccess = list(
            current_allowaccess
        )

        if "snmp" not in desired_allowaccess:
            desired_allowaccess.append(
                "snmp"
            )

        desired = {
            "snmp_community":
                desired_community,

            "interface":
                target_interface,

            "allowaccess":
                desired_allowaccess,

            "snmp_enabled":
                True,
        }

        if not community_exists:
            desired[
                "snmp_id"
            ] = next_snmp_id

        return {
            "operation":
                "configure_snmp",

            "action":
                "MODIFY",

            "change_required":
                True,

            "current": {
                "snmp_communities":
                     current_communities,

                "interface":
                    target_interface,

                "allowaccess":
                    current_allowaccess,
            },

            "desired":
                desired,

            "message":
                (
                    f"FortiGate SNMP ayarları "
                    f"güncellenecek. "
                    f"Community mevcut: "
                    f"{community_exists}, "
                    f"{target_interface} SNMP erişimi: "
                    f"{snmp_access_enabled}."
                ),
        }

def build_change_plan(
    device: dict,
    current_state: dict,
    request: dict,
) -> dict:

    operation = str(
        request.get(
            "operation",
            ""
        )
    ).strip().lower()

    if operation == "create_vlan":

        return build_vlan_change_plan(
            device=device,
            current_state=current_state,
            request=request,
        )
    if operation == "enable_ssh":
        return build_ssh_change_plan(
            device=device,
            current_state=current_state,
            request=request,
        )

    if operation == "change_hostname":

        return build_hostname_change_plan(
            device=device,
            current_state=current_state,
            request=request,
        )

    if operation == "configure_snmp":

        return build_snmp_change_plan(
            device=device,
            current_state=current_state,
            request=request,
        )

    raise ValueError(
        f"Change planner henüz bu operation'ı "
        f"desteklemiyor: {operation}"
    )

