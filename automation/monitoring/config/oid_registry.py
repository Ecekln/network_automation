SYSTEM_OIDS = {
    "common": {
    "hostname": "1.3.6.1.2.1.1.5.0",
    "uptime": "1.3.6.1.2.1.1.3.0",
    "description": "1.3.6.1.2.1.1.1.0",
},
    "cisco": {
        "cpu": "1.3.6.1.4.1.9.9.109.1.1.1.1.8",
        "memory_used": "1.3.6.1.4.1.9.9.48.1.1.1.5",
        "memory_free": "1.3.6.1.4.1.9.9.48.1.1.1.6",
        "cpu_index": 11,
        "memory_index": 1,
        "memory_mode": "used_free",
        "model": "1.3.6.1.2.1.47.1.1.1.1.13.1",
        "serial_number": "1.3.6.1.2.1.47.1.1.1.1.11.1",
    },

    "huawei": {
        "cpu": "1.3.6.1.4.1.2011.5.25.31.1.1.1.1.5",
        "memory_percent": "1.3.6.1.4.1.2011.5.25.31.1.1.1.1.7",
        "resource_index": 67371017,
        "memory_mode": "percent",
    },

    "fortigate": {
        "memory_mode": "unsupported",
    },
}


INTERFACE_OIDS = {
    "name": "1.3.6.1.2.1.31.1.1.1.1",
    "oper_status": "1.3.6.1.2.1.2.2.1.8",

    # 64-bit interface trafik sayaçları
    "hc_in_octets": "1.3.6.1.2.1.31.1.1.1.6",
    "hc_out_octets": "1.3.6.1.2.1.31.1.1.1.10",

    # Interface kapasitesi, Mbps cinsinden
    "high_speed": "1.3.6.1.2.1.31.1.1.1.15",

    # Interface hata ve paket düşürme sayaçları
    "in_errors": "1.3.6.1.2.1.2.2.1.14",#gelen hatalı paket
    "out_errors": "1.3.6.1.2.1.2.2.1.20",#giden hatalı paket
    "in_discards": "1.3.6.1.2.1.2.2.1.13",#girişte düşürülen paket
    "out_discards": "1.3.6.1.2.1.2.2.1.19",#çıkışta düşürülen paket
}
#bunların tamamı IF-MIB satandardı o yüzden vendora göre değil