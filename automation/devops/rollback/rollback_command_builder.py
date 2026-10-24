def build_cisco_rollback_commands(
    plan: dict,
) -> list[str]:

    changes = plan.get(
        "changes",
        {},
    )

    added_vlans = changes.get(
        "added_vlans",
        [],
    )

    hostname_change = changes.get(
        "hostname_change"
    )

    ssh_change = changes.get(
        "ssh_change",
        {},
    )

    added_snmp_communities = changes.get(
        "added_snmp_communities",
        [],
    )

    commands = []

    for vlan_id in added_vlans:
        commands.append(
            f"no vlan {vlan_id}"
        )

    if hostname_change:
        old_hostname = str(
            hostname_change.get(
                "before",
                "",
            )
        ).strip()

        if old_hostname:
            commands.append(
                f"hostname {old_hostname}"
            )

    if ssh_change:

        domain_change = ssh_change.get(
            "domain_name"
        )

        if domain_change:

            before_domain = str(
                domain_change.get(
                    "before","",
                )
            ).strip()

            after_domain = str(
                domain_change.get(
                    "after", "",
                )
            ).strip()

            if before_domain:

                commands.append(
                    f"ip domain-name {before_domain}"
                )

            elif after_domain:

                commands.append(
                    f"no ip domain-name {after_domain}"
                )


        ssh_version_change = ssh_change.get(
            "ssh_version"
        )

        if ssh_version_change:

            before_version = str(
                ssh_version_change.get(
                    "before",  "",
                )
            ).strip()

            after_version = str(
                ssh_version_change.get(
                    "after",
                    "",
                )
            ).strip()

            if before_version == "2":

                commands.append(
                    "ip ssh version 2"
                )

            elif (
                after_version == "2"
                and before_version != "2"
            ):

                commands.append(
                    "no ip ssh version 2"
                )
    for community in added_snmp_communities:

        community = str(
            community
        ).strip()

        if not community:
            continue
 
        commands.append(
            f"no snmp-server community {community}"
        )
    return commands


def build_huawei_rollback_commands(
    plan: dict,
) -> list[str]:

    changes = plan.get(
        "changes",
        {},
    )

    added_vlans = changes.get(
        "added_vlans",
        [],
    )

    service_changes = changes.get(
        "service_changes",
        {},
    )

    hostname_change = changes.get(
        "hostname_change"
    )
    added_snmp_read_communities = changes.get(
        "added_snmp_read_communities",
        [],
    )

    commands = []

    for vlan_id in added_vlans:
        commands.append(
            f"undo vlan {vlan_id}"
        )

    # Hostname / sysname rollback
    if hostname_change:

        old_hostname = str(
            hostname_change.get(
                "before",
                "",
            )
        ).strip()

        if old_hostname:
            commands.append(
                f"sysname {old_hostname}"
            )

    stelnet_change = service_changes.get(
        "stelnet_enabled"
    )

    if (
        stelnet_change
        and stelnet_change.get("before") is False
        and stelnet_change.get("after") is True
    ):
        commands.append(
            "undo stelnet server enable"
        )

    snmp_change = service_changes.get(
        "snmp_read_community_exists"
    )

    if (
        snmp_change
        and snmp_change.get("before") is False
        and snmp_change.get("after") is True
    ):
        commands.append(
            "# SNMP community otomatik silinmedi; "
            "community değeri cihazda şifreli tutuluyor."
        )

    for community in added_snmp_read_communities:

        community = str(
            community
        ).strip()

        if not community:
            continue

        commands.append(
            f"undo snmp-agent community read {community}"
        )

    return commands


def build_fortigate_rollback_commands(plan: dict) -> list[str]:
    changes = plan.get("changes", {})
    added_interfaces = changes.get("added_interfaces", [])
    changed_interfaces = changes.get("changed_interfaces", [])
    hostname_change = changes.get( "hostname_change")
    allowaccess_changes = changes.get(
        "allowaccess_changes",
        [],
    )

    added_snmp_communities = changes.get(
        "added_snmp_communities",
        [],
    )
    

    commands = []


    if hostname_change:

        old_hostname = str(
            hostname_change.get(  "before","", )
        ).strip()

        if old_hostname:
            commands.extend(
                [
                    "config system global",
                    f'set hostname "{old_hostname}"',
                    "end",
                ]
            )

    for interface in added_interfaces:
        interface_name = interface.get("name")

        if not interface_name:
            continue

        commands.extend(
            [
                "config system interface",
                f'delete "{interface_name}"',
                "end",
            ]
        )

    for change in changed_interfaces:
        before = change.get("before", {})
        interface_name = change.get("name")

        if not interface_name:
            continue

        vlan_id = before.get("vlan_id")
        parent_interface = before.get("parent_interface")

        commands.extend(
            [
                "config system interface",
                f'edit "{interface_name}"',
            ]
        )

        if vlan_id is not None:
            commands.append(f"set vlanid {vlan_id}")

        if parent_interface:
            commands.append(
                f'set interface "{parent_interface}"'
            )

        commands.extend(
            [
                "next",
                "end",
            ]
        )

    for change in allowaccess_changes:

        interface_name = str(
            change.get(
                "interface",
                "",
            )
        ).strip()

        before_allowaccess = list(
            change.get(
                "before",
                [],
            )
        )

        if not interface_name:
            continue

        commands.extend(
            [
                "config system interface",
                f'edit "{interface_name}"',
            ]
        )

        if before_allowaccess:

            commands.append(
                "set allowaccess "
                + " ".join(
                     before_allowaccess
                )
            )

        else:

            commands.append(
                "unset allowaccess"
            )

        commands.extend(
            [
                "next",
                "end",
            ]
        )

    for community in added_snmp_communities:

        community_id = (
            community.get("id")
            if isinstance(community, dict)
            else None
        )

        if community_id is None:
            continue

        commands.extend(
            [
                "config system snmp community",
                f"delete {community_id}",
                "end",
            ]
        )

    return commands


def build_rollback_commands(plan: dict) -> list[str]:
    vendor = str(plan.get("vendor", "")).strip().lower()

    if not plan.get("rollback_required"):
        return []

    if vendor == "cisco":
        return build_cisco_rollback_commands(plan)

    if vendor == "huawei":
        return build_huawei_rollback_commands(plan)

    if vendor == "fortigate":
        return build_fortigate_rollback_commands(plan)

    raise ValueError(
        f"Rollback komutu desteklenmeyen vendor: {vendor}"
    )
