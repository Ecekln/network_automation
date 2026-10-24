"""cihazda ne değiştiğini bulur
İki durumu karşılaştırıp değişiklikleri tespit ediyor."""
def get_vlan_ids(state: dict) -> set[int]:
    vlan_ids = state.get(
        "vlan_ids",
        []
    )

    if vlan_ids:
        return {
            int(vlan_id)
            for vlan_id in vlan_ids
        }

    result = set()

    for vlan in state.get(
        "vlans",
        []
    ):
        if isinstance(vlan, dict):
            vlan_id = vlan.get("id")

            if vlan_id is not None:
                result.add(
                    int(vlan_id)
                )

        else:
            result.add(
                int(vlan)
            )

    return result


def build_vlan_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    pre_vlans = get_vlan_ids(
        pre_state
    )

    post_vlans = get_vlan_ids(
        post_state
    )

    added_vlans = sorted(
        post_vlans - pre_vlans
    )

    removed_vlans = sorted(
        pre_vlans - post_vlans
    )

    return {
        "added_vlans":
            added_vlans,

        "removed_vlans":
            removed_vlans,
    }


def build_fortigate_interface_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:
    pre_interfaces = {
        interface["name"]: interface
        for interface in pre_state.get("vlan_interfaces", [])
    }

    post_interfaces = {
        interface["name"]: interface
        for interface in post_state.get("vlan_interfaces", [])
    }

    added_interfaces = []
    removed_interfaces = []
    changed_interfaces = []

    for name, interface in post_interfaces.items():
        if name not in pre_interfaces:
            added_interfaces.append(interface)
            continue

        previous_interface = pre_interfaces[name]

        if (
            previous_interface.get("vlan_id")
            != interface.get("vlan_id")
            or previous_interface.get("parent_interface")
            != interface.get("parent_interface")
        ):
            changed_interfaces.append(
                {
                    "name": name,
                    "before": previous_interface,
                    "after": interface,
                }
            )

    for name, interface in pre_interfaces.items():
        if name not in post_interfaces:
            removed_interfaces.append(interface)

    return {
        "added_interfaces": added_interfaces,
        "removed_interfaces": removed_interfaces,
        "changed_interfaces": changed_interfaces,
    }

def build_fortigate_allowaccess_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    pre_allowaccess = (
        pre_state.get(
            "allowaccess_by_interface",
            {}
        )
    )

    post_allowaccess = (
        post_state.get(
            "allowaccess_by_interface",
            {}
        )
    )

    changes = []

    interfaces = set(
        pre_allowaccess.keys()
    ) | set(
        post_allowaccess.keys()
    )

    for interface_name in interfaces:

        before = list(
            pre_allowaccess.get(
                interface_name,
                []
            )
        )

        after = list(
            post_allowaccess.get(
                interface_name,
                []
            )
        )

        if before != after:

            changes.append(
                {
                    "interface":
                        interface_name,

                    "before":
                        before,

                    "after":
                        after,
                }
            )

    return {
        "allowaccess_changes":
            changes,
    }

def build_fortigate_snmp_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    pre_entries = list(
        pre_state.get(
            "snmp_community_entries",
            [],
        )
    )

    post_entries = list(
        post_state.get(
            "snmp_community_entries",
            [],
        )
    )

    pre_by_name = {
        str(entry.get("name", "")).strip():
            entry
        for entry in pre_entries
        if str(entry.get("name", "")).strip()
    }

    post_by_name = {
        str(entry.get("name", "")).strip():
            entry
        for entry in post_entries
        if str(entry.get("name", "")).strip()
    }

    added = []
    removed = []

    for name, entry in post_by_name.items():

        if name not in pre_by_name:

            added.append(
                {
                    "id":
                        entry.get("id"),

                    "name":
                        name,
                }
            )

    for name, entry in pre_by_name.items():

        if name not in post_by_name:

            removed.append(
                {
                    "id":
                        entry.get("id"),

                    "name":
                        name,
                }
            )

    return {
        "added_snmp_communities":
            added,

        "removed_snmp_communities":
            removed,
    }

def build_hostname_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict | None:

    before = str(
        pre_state.get(
            "hostname",
            ""
        )
    ).strip()

    after = str(
        post_state.get(
            "hostname",
            ""
        )
    ).strip()

    if not before or before == after:
        return None

    return {
        "before":
            before,

        "after":
            after,
    }

def build_cisco_ssh_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    changes = {}

    pre_domain = str(
        pre_state.get(
            "domain_name",
            ""
        )
    ).strip()

    post_domain = str(
        post_state.get(
            "domain_name",
            ""
        )
    ).strip()

    if pre_domain != post_domain:
        changes["domain_name"] = {
            "before": pre_domain,
            "after": post_domain,
        }

    pre_ssh_version = str(
        pre_state.get(
            "ssh_version",
            ""
        )
    ).strip()

    post_ssh_version = str(
        post_state.get(
            "ssh_version",
            ""
        )
    ).strip()

    if pre_ssh_version != post_ssh_version:
        changes["ssh_version"] = {
            "before": pre_ssh_version,
            "after": post_ssh_version,
        }

    return changes

def build_cisco_snmp_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    before = set(
        pre_state.get(
            "snmp_communities",
            [],
        )
    )

    after = set(
        post_state.get(
            "snmp_communities",
            [],
        )
    )

    added = sorted(
        after - before
    )

    removed = sorted(
        before - after
    )

    return {
        "added_snmp_communities":
            added,

        "removed_snmp_communities":
            removed,
    }

def build_huawei_snmp_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:

    before = set(
        pre_state.get(
            "snmp_read_communities",
            [],
        )
    )

    after = set(
        post_state.get(
            "snmp_read_communities",
            [],
        )
    )

    added = sorted(
        after - before
    )

    removed = sorted(
        before - after
    )

    return {
        "added_snmp_read_communities":
            added,

        "removed_snmp_read_communities":
            removed,
    }

def build_service_rollback_plan(
    pre_state: dict,
    post_state: dict,
) -> dict:
    service_changes = {}

    tracked_fields = [
        "stelnet_enabled",
        "snmp_read_community_exists",
    ]

    for field in tracked_fields:
        pre_value = pre_state.get(field)
        post_value = post_state.get(field)

        if pre_value != post_value:
            service_changes[field] = {
                "before": pre_value,
                "after": post_value,
            }

    return service_changes


def build_rollback_plan(
    vendor: str,
    pre_state: dict,
    post_state: dict,
) -> dict:
    normalized_vendor = vendor.strip().lower()

    if normalized_vendor == "cisco":

        vlan_plan = (
            build_vlan_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        ssh_change = (
            build_cisco_ssh_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        hostname_change = (
            build_hostname_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        snmp_plan = (
            build_cisco_snmp_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        return {
            "vendor":
                normalized_vendor,

            "rollback_required":
                bool(
                    vlan_plan[
                        "added_vlans"
                    ]
                    or vlan_plan[
                        "removed_vlans"
                    ]
                    or hostname_change
                    or ssh_change

                    or snmp_plan[
                        "added_snmp_communities"
                    ]
                    or snmp_plan[
                        "removed_snmp_communities"
                    ]
                ),

            "changes": {
                **vlan_plan,

            "hostname_change":
                hostname_change,

            "ssh_change":
                ssh_change,

            "added_snmp_communities":
                snmp_plan[
                    "added_snmp_communities"
                ],

            "removed_snmp_communities":
                snmp_plan[
                    "removed_snmp_communities"
                ],
            },
    }

    if normalized_vendor == "huawei":

        vlan_plan = build_vlan_rollback_plan(
            pre_state=pre_state,
            post_state=post_state,
        )

        service_plan = build_service_rollback_plan(
            pre_state=pre_state,
            post_state=post_state,
        )

        snmp_plan = (
            build_huawei_snmp_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        hostname_change = (
            build_hostname_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        return {
            "vendor":
                normalized_vendor,

            "rollback_required":
                bool(
                    vlan_plan[
                        "added_vlans"
                    ]
                    or vlan_plan[
                        "removed_vlans"
                    ]
                    or service_plan
                    or hostname_change
                    or snmp_plan[
                        "added_snmp_read_communities"
                    ]
                    or snmp_plan[
                        "removed_snmp_read_communities"
                    ]
                ),

            "changes": {
                **vlan_plan,

                "service_changes":
                    service_plan,

                "hostname_change":
                     hostname_change,

                "added_snmp_read_communities":
                    snmp_plan[
                        "added_snmp_read_communities"
                    ],

                "removed_snmp_read_communities":
                    snmp_plan[
                        "removed_snmp_read_communities"
                    ],
            },
        }

    if normalized_vendor == "fortigate":
        snmp_plan = (
            build_fortigate_snmp_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        interface_plan = build_fortigate_interface_rollback_plan(
            pre_state=pre_state,
            post_state=post_state,
        )

        hostname_change = build_hostname_rollback_plan(
            pre_state=pre_state,
            post_state=post_state,
        )
        allowaccess_plan = (
            build_fortigate_allowaccess_rollback_plan(
                pre_state=pre_state,
                post_state=post_state,
            )
        )

        return {
            "vendor":
                normalized_vendor,

            "rollback_required":
                bool(
                    interface_plan["added_interfaces"]
                    or interface_plan["removed_interfaces"]
                    or interface_plan["changed_interfaces"]
                    or hostname_change
                    or allowaccess_plan["allowaccess_changes"]
                    or snmp_plan["added_snmp_communities"]
                    or snmp_plan["removed_snmp_communities"]
                ),

            "changes": {
                **interface_plan,
                "hostname_change":
                    hostname_change,

                "allowaccess_changes":
                    allowaccess_plan[
                        "allowaccess_changes"
                    ],

                "added_snmp_communities":
                    snmp_plan[
                        "added_snmp_communities"
                    ],

                "removed_snmp_communities":
                    snmp_plan[
                        "removed_snmp_communities"
                    ],
            },
        }

    raise ValueError(
        f"Rollback planı desteklenmeyen vendor: {vendor}"
    )
