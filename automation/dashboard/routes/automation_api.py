import json
from pathlib import Path

from fastapi import APIRouter

from automation.dashboard.services.json_service import (
    read_json_file,
)
from automation.utils.excel_reader import (
    read_devices,
    update_device_hostname,
)
from automation.devops.deploy.config_deployer import (
    read_generated_config,
)
from automation.devops.deploy.vendor_deployer import (
    deploy_config,
    get_current_config,
)
from automation.devops.config.config_backup import (
    save_config_backup,
)
from automation.devops.config.config_verifier import (
    verify_config,
)
from automation.devops.deploy.deploy_logger import (
    write_deploy_log,
)
from automation.devops.deploy.deployment_result import (
    write_deployment_result,
)
from automation.devops.rollback.state_collector import (
    capture_device_state,
)
from automation.devops.rollback.rollback_builder import (
    build_rollback_plan,
)
from automation.devops.rollback.rollback_command_builder import (
    build_rollback_commands,
)
from automation.devops.rollback.rollback_executor import (
    execute_rollback,
)
from automation.devops.config.change_planner import (
    build_change_plan,
)
from automation.devops.config.config_generator import (
    generate_config_from_intent,
)
from netmiko.exceptions import (
    NetmikoTimeoutException,
    NetmikoAuthenticationException,
)


router = APIRouter(
    prefix="/api/automation",
    tags=["automation"],
)


DEPLOYMENT_RESULT_FILE = Path(
    "automation/output/deployment_result.json"
)

DEPLOYMENT_LOG_FILE = Path(
    "automation/logs/deployments.jsonl"
)
DEVICE_FILE = Path(
    "automation/devices/configurations.xlsx"
)


@router.get("/latest")
def get_latest_deployment():
    return read_json_file(
        DEPLOYMENT_RESULT_FILE,
        {},
    )


@router.get("/history")
def get_deployment_history(
    limit: int = 20,
):
    if not DEPLOYMENT_LOG_FILE.exists():
        return {
            "history": [],
        }

    records = []

    with DEPLOYMENT_LOG_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:
            line = line.strip()

            if not line:
                continue

            try:
                records.append(
                    json.loads(line)
                )

            except json.JSONDecodeError:
                continue

    records = records[-limit:]
    records.reverse()

    return {
        "history": records,
    }

@router.get("/devices")
def get_automation_devices():
    devices = read_devices(
        DEVICE_FILE
    )

    result = []

    for device in devices:
        result.append(
            {
                "hostname": device.get(
                    "Hostname"
                ),
                "vendor": device.get(
                    "Vendor"
                ),
                "ip_address": device.get(
                    "IP_Address"
                ),
            }
        )

    return {
        "devices": result,
    }


@router.get("/dry-run/{hostname}")
def get_dry_run(
    hostname: str,
):
    try:
        commands = read_generated_config(
            hostname
        )

    except FileNotFoundError as error:
        return {
            "status": "ERROR",
            "hostname": hostname,
            "message": str(error),
            "commands": [],
        }

    except ValueError as error:
        return {
            "status": "ERROR",
            "hostname": hostname,
            "message": str(error),
            "commands": [],
        }

    return {
        "status": "SUCCESS",
        "hostname": hostname,
        "message": (
            "Dry Run hazırlandı. "
            "Komutlar cihaza gönderilmedi."
        ),
        "command_count": len(
            commands
        ),
        "commands": commands,
    }

@router.get("/dry-run")
def get_dry_run_by_target(
    select_by: str,
    target: str = "",
    operation: str = "",
    vlan_id: int | None = None,
    vlan_name: str = "",
    new_hostname: str = "",
    domain_name: str = "",
    snmp_community: str = "",
    syslog_server: str = "",
    parent_interface: str = "",
    vdom: str = "",
):
    devices = read_devices(
        DEVICE_FILE
    )

    select_by = (
        select_by
        .strip()
        .lower()
    )

    target = target.strip()

    selected_devices = []

    if select_by == "device":

        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Hostname",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "vendor":

        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Vendor",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "ip":

        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "IP_Address",
                    ""
                )
            ).strip()
            == target
        ]

    elif select_by == "all":

        selected_devices = devices

    else:

        return {
            "status": "ERROR",
            "message": (
                "Geçersiz seçim tipi."
            ),
            "results": [],
        }


    if not selected_devices:

        return {
            "status": "ERROR",
            "message": (
                "Seçime uygun cihaz bulunamadı."
            ),
            "results": [],
        }

    request = {
        "operation": operation,
        "vlan_id": vlan_id,
        "vlan_name": vlan_name,
        "new_hostname": new_hostname,
        "domain_name": domain_name,
        "snmp_community": snmp_community,
        "syslog_server": syslog_server,
        "parent_interface": parent_interface,
        "vdom": vdom,
    }


    results = []

    for device in selected_devices:

        hostname = device.get(
            "Hostname"
        )

        try:

            device_state = capture_device_state(
                device
            )

            current_state = (
                device_state.get(
                    "state",
                    {}
                )
            )

# Her cihaz kendi request kopyasını kullansın.
# Böylece bir cihaz için yapılan değişiklik
# diğer cihazlara taşınmaz.
            device_request = request.copy()

            vendor = str(
                device.get(
                    "Vendor",
                    ""
                )
            ).strip().lower()


# All Devices / Vendor gibi toplu seçimlerde
# FortiGate Enable SSH için interface otomatik seç.
            if (
                operation == "enable_ssh"
                and vendor == "fortigate"
                and not str(
                    device_request.get(
                        "parent_interface",
                        ""
                    )
                ).strip()
            ):

                ssh_interfaces = (
                    current_state.get(
                        "ssh_interfaces",
                        []
                    )
                )

                interfaces = (
                    current_state.get(
                        "interfaces",
                        []
                    )
                )

    # SSH zaten bir interface üzerinde açıksa
    # onu kullan.
                if ssh_interfaces:

                    device_request[
                        "parent_interface"
                    ] = ssh_interfaces[0]

    # Aksi halde FortiGate'lerde yaygın management
    # interface olan port1 varsa onu kullan.
                elif "port1" in interfaces:

                    device_request[
                        "parent_interface"
                    ] = "port1"

    # Son çare olarak ilk interface'i kullan.
                elif interfaces:

                    device_request[
                        "parent_interface"
                    ] = interfaces[0]


            change_plan = build_change_plan(
                device=device,
                current_state=current_state,
                request=device_request,
            )
            if (
                operation == "configure_snmp"
                and str(
                    device.get(
                        "Vendor",
                        ""
                    )
                ).strip().lower() == "fortigate"
                and change_plan.get(
                    "change_required"
                )
            ):

                snmp_id = (
                    change_plan
                    .get(
                        "desired",
                        {}
                    )
                    .get(
                        "snmp_id"
                    )
                )

                if snmp_id is not None:
                    device_request[
                        "snmp_id"
                    ] = snmp_id

                desired_snmp = (
                    change_plan.get(
                        "desired",
                        {}
                    )
                )

                snmp_global_enable = (
                    desired_snmp.get(
                        "snmp_enabled",
                        False
                    )
                )

                if snmp_global_enable:
                    device_request[
                        "snmp_global_enable"
                    ] = "TRUE"

                snmp_interface = (
                    desired_snmp.get(
                        "interface",
                        ""
                    )
                )

                snmp_allowaccess = (
                    desired_snmp.get(
                        "allowaccess",
                        []
                    )
                )

                if snmp_interface:
                    device_request[
                        "snmp_interface"
                    ] = snmp_interface

                if snmp_allowaccess:
                    device_request[
                        "snmp_allowaccess"
                    ] = " ".join(
                        snmp_allowaccess
                    )

            if (
                operation == "enable_ssh"
                and str(
                    device.get(
                        "Vendor",
                        ""
                    )
                ).strip().lower() == "fortigate"
                and change_plan.get(
                    "change_required"
                )
            ):

                desired_allowaccess = (
                    change_plan
                    .get(
                        "desired",
                        {}
                    )
                    .get(
                       "allowaccess",
                        []
                    )
                )

                device_request[
                    "ssh_allowaccess"
                ] = " ".join(
                    desired_allowaccess
                )

            if not change_plan["change_required"]:

                commands = []

                status = "NO_CHANGE"

            else:

                generated_config = (
                    generate_config_from_intent(
                        device=device,
                        request=device_request,
                    )
                ) 

                commands = [
                    line.rstrip()
                    for line in generated_config.splitlines()
                    if line.strip()
                ]

                status = "SUCCESS"

            results.append(
                {
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        status,

                    "command_count":
                        len(commands),

                    "commands":
                        commands,

                    "current_state":
                        current_state,

                    "change_plan":
                        change_plan,

                    "change_required":
                        change_plan[
                            "change_required"
                        ],
                }
            )

        except (
            FileNotFoundError,
            ValueError,
            NetmikoTimeoutException,
            NetmikoAuthenticationException,
            TimeoutError,
        ) as error:

            results.append(
                {
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        "ERROR",

                    "message":
                        str(error),

                    "commands":
                        [],
                }
            )


    return {
        "status": "SUCCESS",

        "select_by":
            select_by,

        "target":
            target,

        "device_count":
            len(results),

        "message": (
            f"{len(results)} cihaz için "
            "Dry Run hazırlandı. "
            "Komutlar cihazlara gönderilmedi."
        ),

        "results":
            results,
    }

@router.post("/backup")
def backup_target(
    select_by: str,
    target: str = "",
):
    devices = read_devices(
        DEVICE_FILE
    )

    select_by = (
        select_by
        .strip()
        .lower()
    )

    target = target.strip()

    selected_devices = []

    if select_by == "device":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Hostname",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "vendor":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Vendor",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "ip":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "IP_Address",
                    ""
                )
            ).strip()
            == target
        ]

    elif select_by == "all":
        selected_devices = devices

    else:
        return {
            "status": "ERROR",
            "message": "Geçersiz seçim tipi.",
            "results": [],
        }

    if not selected_devices:
        return {
            "status": "ERROR",
            "message": "Seçime uygun cihaz bulunamadı.",
            "results": [],
        }

    results = []

    for device in selected_devices:
        hostname = device.get(
            "Hostname"
        )

        try:
            current_config = (
                get_current_config(
                    device
                )
            )

            backup_path = (
                save_config_backup(
                    device,
                    current_config,
                )
            )

            results.append(
                {
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        "SUCCESS",

                    "backup_file":
                        str(
                            backup_path
                        ),
                }
            )

        except Exception as error:
            results.append(
                {
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        "ERROR",

                    "message":
                        str(error),
                }
            )

    return {
        "status": "SUCCESS",
        "device_count":
            len(results),

        "message": (
            f"{len(results)} cihaz için "
            "backup işlemi tamamlandı."
        ),

        "results":
            results,
    }

@router.post("/deploy")
def deploy_target(
    select_by: str,
    target: str = "",
    operation: str = "",
    vlan_id: int | None = None,
    vlan_name: str = "",
    new_hostname: str = "",
    domain_name: str = "",
    snmp_community: str = "",
    syslog_server: str = "",
    parent_interface: str = "",
    vdom: str = "",
):
    devices = read_devices(
        DEVICE_FILE
    )

    select_by = (
        select_by
        .strip()
        .lower()
    )

    target = target.strip()

    selected_devices = []

    if select_by == "device":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Hostname",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "vendor":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "Vendor",
                    ""
                )
            ).strip().lower()
            == target.lower()
        ]

    elif select_by == "ip":
        selected_devices = [
            device
            for device in devices
            if str(
                device.get(
                    "IP_Address",
                    ""
                )
            ).strip()
            == target
        ]

    elif select_by == "all":
        selected_devices = devices

    else:
        return {
            "status": "ERROR",
            "message": "Geçersiz seçim tipi.",
            "results": [],
        }

    if not selected_devices:
        return {
            "status": "ERROR",
            "message": "Seçime uygun cihaz bulunamadı.",
            "results": [],
        }

    request = {
        "operation": operation,
        "vlan_id": vlan_id,
        "vlan_name": vlan_name,
        "new_hostname": new_hostname,
        "domain_name": domain_name,
        "snmp_community": snmp_community,
        "syslog_server": syslog_server,
        "parent_interface": parent_interface,
        "vdom": vdom,
    }

    results = []

    for device in selected_devices:

        hostname = device.get(
            "Hostname"
        )

        try:
        # 1. Deploy öncesi gerçek cihaz durumunu oku
            pre_state = capture_device_state(
                device
            )
            print("STEP 1 - pre_state OK")

            current_state = pre_state.get(
                "state",
                {},
            )

        # 2. Mevcut durum ile kullanıcının isteğini karşılaştır
            change_plan = build_change_plan(
                device=device,
                current_state=current_state,
                request=request,
            )

            if (
                operation == "configure_snmp"
                and str(
                    device.get(
                        "Vendor",
                        ""
                    )
                ).strip().lower() == "fortigate"
                and change_plan.get(
                    "change_required"
                )
            ):

                snmp_id = (
                    change_plan
                    .get(
                        "desired",
                        {}
                    )
                    .get(
                        "snmp_id"
                    )
                )

                if snmp_id is not None:
                    request[
                        "snmp_id"
                    ] = snmp_id

                desired_snmp = (
                    change_plan.get(
                        "desired",
                        {}
                    )
                )

                snmp_global_enable = (
                    desired_snmp.get(
                        "snmp_enabled",
                        False
                    )
                )

                if snmp_global_enable:
                    request[
                        "snmp_global_enable"
                    ] = "TRUE"

                snmp_interface = (
                    desired_snmp.get(
                        "interface",
                        ""
                    )
                )

                snmp_allowaccess = (
                    desired_snmp.get(
                        "allowaccess",
                        []
                    )
                )

                if snmp_interface:
                    request[
                        "snmp_interface"
                    ] = snmp_interface

                if snmp_allowaccess:
                    request[
                        "snmp_allowaccess"
                    ] = " ".join(
                        snmp_allowaccess
                    )

            if (
                operation == "enable_ssh"
                and str(
                    device.get(
                        "Vendor",
                        ""
                    )
                ).strip().lower() == "fortigate"
                and change_plan.get(
                "change_required"
                )
            ):

                desired_allowaccess = (
                    change_plan
                    .get(
                        "desired",
                        {}
                    )
                    .get(
                        "allowaccess",
                        []
                    )
                )

                request[
                    "ssh_allowaccess"
                ] = " ".join(
                    desired_allowaccess
                )
            print(
                "STEP 2 - change_plan:",
                change_plan
            )

        # 3. Değişiklik gerekmiyorsa deploy yapma
            if not change_plan["change_required"]:

                results.append(
                    {
                        "hostname": hostname,

                        "vendor":
                            device.get(
                                "Vendor"
                            ),

                        "ip_address":
                            str(
                                device.get(
                                    "IP_Address"
                                )
                            ),

                        "status":
                            "NO_CHANGE",

                        "message":
                            change_plan[
                                "message"
                            ],

                        "change_required":
                            False,

                        "change_plan":
                            change_plan,

                        "commands":
                            [],
                    }
                )

                continue

            # 4. Sadece gerekli config'i üret
            generated_config = (
                generate_config_from_intent(
                    device=device,
                    request=request,
                )
            )

            commands = [
                line.rstrip()
                for line in generated_config.splitlines()
                if line.strip()
            ]

            print(
                "STEP 3 - commands:",
                commands
            )


             # 5. Backup
            print("STEP 4 - backup basliyor")

            current_config = get_current_config(
                device
            )

            backup_path = save_config_backup(
                device,
                current_config,
            )

            print(
                "STEP 5 - backup OK:",
                backup_path
            )


            # 6. Deploy
            print("STEP 6 - deploy basliyor")
 
            deploy_output = deploy_config(
                device,
                commands,
            )

            print("STEP 7 - deploy OK")
            print(deploy_output)


             # 7. Verify
            print("STEP 8 - verify basliyor")

            verification = verify_config(
                device,
                commands,
                
            )

            print(
                "STEP 9 - verify:",
                verification
            )

            # 8. Deploy sonrası durum
            post_state = capture_device_state(
                device
            )

            print("STEP 10 - post_state:", post_state)

            # Hostname başarıyla değiştiyse
            # Excel envanterini de güncelle
            inventory_update = {
                "status": "SKIPPED",
                "message": "Envanter güncellemesi gerekmiyor.",
            }

            if (
                operation == "change_hostname"
                and verification["status"] == "SUCCESS"
            ):

                old_hostname = str(
                    hostname
                ).strip()

                new_inventory_hostname = str(
                    request.get(
                        "new_hostname",""
                    )
                ).strip()

                if (
                    new_inventory_hostname
                    and old_hostname.lower()
                    != new_inventory_hostname.lower()
                ):

                    try:
                        inventory_update = (
                            update_device_hostname(
                                file_path=DEVICE_FILE,
                                old_hostname=old_hostname,
                                new_hostname=new_inventory_hostname,
                            )
                        )

                        inventory_update["message"] = (
                            f"Excel envanteri güncellendi: "
                            f"{old_hostname} → "
                            f"{new_inventory_hostname}"
                        )

                    except Exception as error:

                        inventory_update = {
                            "status": "ERROR",
                            "message": (
                                "Hostname cihazda değişti ancak "
                                "Excel envanteri güncellenemedi: "
                                f"{error}"
                            ),
                        }

           # 9. Rollback planı
            rollback_plan = build_rollback_plan(
                vendor=device["Vendor"],
                pre_state=pre_state["state"],
                post_state=post_state["state"],
            )

            rollback_commands = build_rollback_commands(
                rollback_plan
            )

            rollback_needed = (
                verification["status"] == "FAILED"
                and rollback_plan["rollback_required"]
            )

            # 10. Gerekirse rollback gerçekten çalıştır
            if rollback_needed:
                rollback_execution = execute_rollback(
                    device=device,
                    commands=rollback_commands,
                )

                rollback_status = rollback_execution["status" ]

                rollback_message = rollback_execution[ "message" ]

                if rollback_status == "SUCCESS":
                    overall_status = "ROLLED_BACK"

                else:
                    overall_status = "ROLLBACK_FAILED"

            else:

                rollback_status = "NOT_REQUIRED"

                rollback_message = (
                    "Rollback gerekli değil."
                )

                rollback_execution = {
                    "status": rollback_status,
                    "message": rollback_message,
                    "commands": [],
                    "output": "",
                }

                if verification["status"] in [
                    "SUCCESS",
                    "SKIPPED",
                ]:
                    overall_status = "SUCCESS"

                else:
                    overall_status = "FAILED"

            # 8. Sonuç dosyası
            write_deployment_result(
                device=device,
                deployment_status=overall_status,
                verification_status=verification[
                    "status"
                ],
                backup_file=backup_path,
                commands=commands,
                rollback_required=rollback_plan[
                    "rollback_required"
                ],
                rollback_status=rollback_status,
                rollback_message=rollback_message,
                pre_state=pre_state,
                post_state=post_state,
                rollback_plan=rollback_plan,
                rollback_commands=rollback_commands,
                rollback_execution=rollback_execution,
            )

            # 9. Log
            write_deploy_log(
                device=device,
                operation="DEPLOY",
                status=overall_status,
                message=verification[
                    "message"
                ],
                commands=commands,
            )

            results.append(
                {
                    "inventory_update":
                        inventory_update,
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        overall_status,

                    "backup_file":
                        str(
                            backup_path
                        ),

                    "verification_status":
                        verification[
                            "status"
                        ],

                    "verification_message":
                        verification[
                            "message"
                        ],

                    "rollback_required":
                        rollback_needed,

                    "rollback_status":
                        rollback_status,

                    "rollback_commands":
                        rollback_commands
                        if rollback_needed
                        else [],

                    "rollback_execution":
                        rollback_execution,

                    "deploy_output":
                        deploy_output,
                }
            )

        except Exception as error:

            results.append(
                {
                    "hostname":
                        hostname,

                    "vendor":
                        device.get(
                            "Vendor"
                        ),

                    "ip_address":
                        str(
                            device.get(
                                "IP_Address"
                            )
                        ),

                    "status":
                        "ERROR",

                    "message":
                        str(error),
                }
            )

    return {
        "status": "SUCCESS",
        "device_count":
            len(results),

        "message": (
            f"{len(results)} cihaz için "
            "deploy işlemi tamamlandı."
        ),

        "results":
            results,
    }