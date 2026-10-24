from pprint import pprint

from automation.devops.rollback.rollback_builder import build_rollback_plan


def test_cisco():
    pre_state = {
        "vlans": [1, 10, 35],
    }

    post_state = {
        "vlans": [1, 10, 35, 333],
    }

    result = build_rollback_plan(
        vendor="cisco",
        pre_state=pre_state,
        post_state=post_state,
    )

    print("\nCISCO ROLLBACK PLANI")
    pprint(result)


def test_huawei():
    pre_state = {
        "vlans": [1, 20, 35],
        "stelnet_enabled": True,
        "snmp_read_community_exists": True,
    }

    post_state = {
        "vlans": [1, 20, 35, 702],
        "stelnet_enabled": True,
        "snmp_read_community_exists": True,
    }

    result = build_rollback_plan(
        vendor="huawei",
        pre_state=pre_state,
        post_state=post_state,
    )

    print("\nHUAWEI ROLLBACK PLANI")
    pprint(result)


def test_fortigate():
    pre_state = {
        "interfaces": [
            "port1",
            "vlan30",
        ],
        "vlan_interfaces": [
            {
                "name": "vlan30",
                "vlan_id": 30,
                "parent_interface": "port1",
            }
        ],
    }

    post_state = {
        "interfaces": [
            "port1",
            "vlan30",
            "vlan703",
        ],
        "vlan_interfaces": [
            {
                "name": "vlan30",
                "vlan_id": 30,
                "parent_interface": "port1",
            },
            {
                "name": "vlan703",
                "vlan_id": 703,
                "parent_interface": "port1",
            },
        ],
    }

    result = build_rollback_plan(
        vendor="fortigate",
        pre_state=pre_state,
        post_state=post_state,
    )

    print("\nFORTIGATE ROLLBACK PLANI")
    pprint(result)


def main():
    test_cisco()
    test_huawei()
    test_fortigate()


if __name__ == "__main__":
    main()
