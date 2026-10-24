from pprint import pprint

from automation.devops.rollback.rollback_command_builder import (
    build_rollback_commands,
)


def test_cisco():
    plan = {
        "vendor": "cisco",
        "rollback_required": True,
        "changes": {
            "added_vlans": [333],
            "removed_vlans": [],
        },
    }

    commands = build_rollback_commands(plan)

    print("\nCISCO ROLLBACK KOMUTLARI")
    pprint(commands)


def test_huawei():
    plan = {
        "vendor": "huawei",
        "rollback_required": True,
        "changes": {
            "added_vlans": [702],
            "removed_vlans": [],
            "service_changes": {
                "stelnet_enabled": {
                    "before": False,
                    "after": True,
                }
            },
        },
    }

    commands = build_rollback_commands(plan)

    print("\nHUAWEI ROLLBACK KOMUTLARI")
    pprint(commands)


def test_fortigate():
    plan = {
        "vendor": "fortigate",
        "rollback_required": True,
        "changes": {
            "added_interfaces": [
                {
                    "name": "vlan703",
                    "vlan_id": 703,
                    "parent_interface": "port1",
                }
            ],
            "removed_interfaces": [],
            "changed_interfaces": [],
        },
    }

    commands = build_rollback_commands(plan)

    print("\nFORTIGATE ROLLBACK KOMUTLARI")
    pprint(commands)


def main():
    test_cisco()
    test_huawei()
    test_fortigate()


if __name__ == "__main__":
    main()
