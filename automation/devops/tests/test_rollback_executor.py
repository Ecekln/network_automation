from unittest.mock import MagicMock, patch

from automation.devops.rollback.rollback_executor import execute_rollback


TEST_DEVICE = {
    "Hostname": "TEST_DEVICE",
    "Vendor": "Cisco",
    "IP_Address": "192.0.2.10",
    "Username": "test",
    "Password": "test",
}


def test_success():
    fake_connection = MagicMock()
    fake_connection.send_config_set.return_value = (
        "configure terminal\n"
        "no vlan 333\n"
        "end"
    )

    with patch(
        "automation.devops.rollback.rollback_executor.ConnectHandler",
        return_value=fake_connection,
    ):
        result = execute_rollback(
            TEST_DEVICE,
            ["no vlan 333"],
        )

    assert result["status"] == "SUCCESS"
    assert result["commands"] == ["no vlan 333"]
    fake_connection.disconnect.assert_called_once()

    print("\nSUCCESS TEST")
    print(result)


def test_command_error():
    fake_connection = MagicMock()
    fake_connection.send_config_set.return_value = (
        "% Invalid input detected"
    )

    with patch(
        "automation.devops.rollback.rollback_executor.ConnectHandler",
        return_value=fake_connection,
    ):
        result = execute_rollback(
            TEST_DEVICE,
            ["no vlan 333"],
        )

    assert result["status"] == "FAILED"
    fake_connection.disconnect.assert_called_once()

    print("\nCOMMAND ERROR TEST")
    print(result)


def test_empty_commands():
    result = execute_rollback(
        TEST_DEVICE,
        [],
    )

    assert result["status"] == "SKIPPED"

    print("\nEMPTY COMMAND TEST")
    print(result)


def main():
    test_success()
    test_command_error()
    test_empty_commands()

    print("\nTÜM EXECUTOR TESTLERİ BAŞARILI")


if __name__ == "__main__":
    main()