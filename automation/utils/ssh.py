from netmiko import ConnectHandler


def connect_device(device):
    """
    Cihaza SSH ile bağlanır ve bilgilerini döndürür.
    """

    vendor = device["Vendor"].lower()

    if vendor == "fortigate":
        device_type = "fortinet"

    elif vendor == "cisco":
        device_type = "cisco_ios"

    elif vendor == "huawei":
        device_type = "huawei"

    else:
        raise ValueError(f"Desteklenmeyen üretici: {vendor}")

    connection = ConnectHandler(
        device_type=device_type,
        host=device["IP_Adress"],
        username=device["Username"],
        password=device["Password"],
    )

    return connection 