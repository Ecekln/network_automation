let automationDevices = [];

function formatAutomationDate(value) {
    if (!value) {
        return "—";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return date.toLocaleString(
        "tr-TR"
    );
}


function createAutomationStatus(value) {
    if (!value) {
        return "—";
    }

    return String(value)
        .replaceAll("_", " ");
}


async function loadLatestDeployment() {

    const response =
        await fetch(
            "/api/automation/latest"
        );

    if (!response.ok) {
        throw new Error(
            `Latest deployment HTTP ${response.status}`
        );
    }

    const data =
        await response.json();


    document.getElementById(
        "automationDevice"
    ).textContent =
        data.device_name || "—";


    document.getElementById(
        "automationLastOperation"
    ).textContent =
        data.operation || "—";


    document.getElementById(
        "automationDeployment"
    ).textContent =
        createAutomationStatus(
            data.deployment_status
        );


    document.getElementById(
        "automationVerification"
    ).textContent =
        createAutomationStatus(
            data.verification_status
        );


    document.getElementById(
        "automationBackup"
    ).textContent =
        createAutomationStatus(
            data.backup_status
        );


    document.getElementById(
        "automationRollback"
    ).textContent =
        createAutomationStatus(
            data.rollback_status
        );
}


async function loadDeploymentHistory() {

    const response =
        await fetch(
            "/api/automation/history?limit=20"
        );

    if (!response.ok) {
        throw new Error(
            `Deployment history HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    const tbody =
        document.getElementById(
            "automationHistoryTable"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    const history =
        data.history || [];


    if (history.length === 0) {

        tbody.innerHTML = `
            <tr>
                <td colspan="6">
                    Deployment history bulunamadı.
                </td>
            </tr>
        `;

        return;
    }


    for (const item of history) {

        const row =
            document.createElement("tr");

        row.innerHTML = `
            <td>
                ${formatAutomationDate(
            item.timestamp
        )}
            </td>

            <td>
                <strong>
                    ${item.device_name ?? "—"}
                </strong>
            </td>

            <td>
                ${item.vendor ?? "—"}
            </td>

            <td>
                ${item.operation ?? "—"}
            </td>

            <td>
                ${item.status ?? "—"}
            </td>

            <td>
                ${item.message ?? "—"}
            </td>
        `;

        tbody.appendChild(row);
    }
}

async function loadAutomationDevices() {
    const response =
        await fetch(
            "/api/automation/devices"
        );

    if (!response.ok) {
        throw new Error(
            `Automation devices HTTP ${response.status
            }`
        );
    }

    const data =
        await response.json();

    automationDevices =
        data.devices || [];

    updateAutomationTargets();
}

function updateAutomationTargets() {
    const typeSelect =
        document.getElementById(
            "automationTargetType"
        );

    const targetSelect =
        document.getElementById(
            "automationTargetSelect"
        );

    const targetInput =
        document.getElementById(
            "automationTargetInput"
        );

    const ipList =
        document.getElementById(
            "automationIpList"
        );

    if (
        !typeSelect ||
        !targetSelect ||
        !targetInput
    ) {
        return;
    }


    const type =
        typeSelect.value;


    /*
     * IP ADDRESS
     *
     * Dropdown yerine yazılabilir
     * input gösterilir.
     */
    if (type === "ip") {

        const ipSearch =
            document.getElementById(
                "automationIpSearch"
            );

        targetSelect.style.display =
            "none";

        if (ipSearch) {
            ipSearch.style.display =
                "block";
        }

        targetInput.value = "";

        targetInput.placeholder =
            "Örn: 192.168.88.2";

        return;
    }


    /*
     * Diğer seçimlerde input gizli,
     * dropdown görünür.
     */

    const ipSearch =
        document.getElementById(
            "automationIpSearch"
        );

    if (ipSearch) {
        ipSearch.style.display =
            "none";
    }

    targetSelect.style.display =
        "block";

    targetSelect.disabled =
        false;

    targetSelect.innerHTML = "";


    /*
     * ALL DEVICES
     */
    if (type === "all") {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            "all";

        option.textContent =
            "All Devices";

        targetSelect.appendChild(
            option
        );

        targetSelect.disabled =
            true;

        return;
    }


    /*
     * Default seçenek
     */
    const defaultOption =
        document.createElement(
            "option"
        );

    defaultOption.value = "";

    defaultOption.textContent =
        "Select Target";

    targetSelect.appendChild(
        defaultOption
    );


    let values = [];


    /*
     * DEVICE
     */
    if (type === "device") {

        values =
            automationDevices.map(
                (device) => ({
                    value:
                        device.hostname,

                    label:
                        `${device.hostname} - ${device.vendor}`,
                })
            );
    }


    /*
     * VENDOR
     */
    else if (type === "vendor") {

        const vendors =
            [
                ...new Set(
                    automationDevices
                        .map(
                            (device) =>
                                device.vendor
                        )
                        .filter(Boolean)
                ),
            ];


        values =
            vendors.map(
                (vendor) => ({
                    value:
                        vendor,

                    label:
                        vendor,
                })
            );
    }


    /*
     * Seçenekleri oluştur
     */
    for (const item of values) {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            item.value;

        option.textContent =
            item.label;

        targetSelect.appendChild(
            option
        );
    }
}

function updateAutomationOperationFields() {
    const operation =
        document.getElementById(
            "automationOperation"
        )?.value || "";

    const typeSelect =
        document.getElementById(
            "automationTargetType"
        );

    const targetSelect =
        document.getElementById(
            "automationTargetSelect"
        );

    const targetInput =
        document.getElementById(
            "automationTargetInput"
        );


    const container =
        document.getElementById(
            "automationOperationFields"
        );

    const vlanFields =
        document.getElementById(
            "automationVlanFields"
        );

    const hostnameFields =
        document.getElementById(
            "automationHostnameFields"
        );

    const sshFields =
        document.getElementById(
            "automationSshFields"
        );

    const snmpFields =
        document.getElementById(
            "automationSnmpFields"
        );

    const syslogFields =
        document.getElementById(
            "automationSyslogFields"
        );
    const fortigateInterfaceFields =
        document.getElementById(
            "automationFortigateInterfaceFields"
        );

    const fortigateVlanFields =
        document.getElementById(
            "automationFortigateVlanFields"
        );


    if (!container) {
        return;
    }


    container.style.display = "none";

    if (vlanFields) {
        vlanFields.style.display = "none";
    }

    if (hostnameFields) {
        hostnameFields.style.display = "none";
    }

    if (sshFields) {
        sshFields.style.display = "none";
    }

    if (snmpFields) {
        snmpFields.style.display = "none";
    }

    if (syslogFields) {
        syslogFields.style.display = "none";
    }
    if (fortigateInterfaceFields) {
        fortigateInterfaceFields.style.display =
            "none";
    }

    if (fortigateVlanFields) {
        fortigateVlanFields.style.display = "none";
    }


    if (!operation) {
        return;
    }


    container.style.display = "block";


    let vendor = "";

    const selectBy =
        typeSelect?.value || "";


    if (selectBy === "vendor") {

        vendor =
            targetSelect?.value
                ?.trim()
                .toLowerCase()
            || "";

    } else if (selectBy === "device") {

        const hostname =
            targetSelect?.value || "";

        const device =
            automationDevices.find(
                item =>
                    String(
                        item.hostname || ""
                    ).trim()
                    === hostname
            );

        vendor =
            String(
                device?.vendor || ""
            )
                .trim()
                .toLowerCase();

    } else if (selectBy === "ip") {

        const ip =
            targetInput?.value
                ?.trim()
            || "";

        const device =
            automationDevices.find(
                item =>
                    String(
                        item.ip_address || ""
                    ).trim()
                    === ip
            );

        vendor =
            String(
                device?.vendor || ""
            )
                .trim()
                .toLowerCase();
    }


    if (operation === "create_vlan") {

        if (vlanFields) {
            vlanFields.style.display = "block";
        }

        if (vendor === "fortigate") {

            if (fortigateInterfaceFields) {
                fortigateInterfaceFields.style.display =
                    "block";
            }

            if (fortigateVlanFields) {
                fortigateVlanFields.style.display =
                    "block";
            }
        }
    }

    else if (
        operation === "change_hostname"
    ) {

        if (hostnameFields) {
            hostnameFields.style.display =
                "block";
        }
    }

    else if (
        operation === "enable_ssh"
    ) {

        if (
            vendor === "cisco" &&
            sshFields
        ) {
            sshFields.style.display =
                "block";
        }
        if (
            vendor === "fortigate" &&
            fortigateInterfaceFields
        ) {
            fortigateInterfaceFields.style.display =
                "block";
        }

        else if (
            vendor === "fortigate"
        ) {

            const message =
                document.getElementById(
                    "automationActionMessage"
                );

            if (message) {
                message.textContent =
                    "FortiGate SSH Enable işlemi henüz desteklenmiyor.";
            }
        }

    }

    else if (
        operation === "configure_snmp"
    ) {

        if (snmpFields) {
            snmpFields.style.display =
                "block";
        }
    }

    else if (
        operation === "configure_syslog"
    ) {

        if (syslogFields) {
            syslogFields.style.display =
                "block";
        }
    }


    else if (
        operation ===
        "configure_syslog"
    ) {

        syslogFields.style.display =
            "block";
    }
}

async function runAutomationDryRun() {
    const typeSelect =
        document.getElementById(
            "automationTargetType"
        );

    const targetSelect =
        document.getElementById(
            "automationTargetSelect"
        );

    const message =
        document.getElementById(
            "automationActionMessage"
        );

    const preview =
        document.getElementById(
            "automationPreviewContent"
        );


    const selectBy =
        typeSelect?.value || "";

    const targetInput =
        document.getElementById(
            "automationTargetInput"
        );


    let target = "";

    const operation =
        document.getElementById(
            "automationOperation"
        )?.value || "";

    const vlanId =
        document.getElementById(
            "automationVlanId"
        )?.value || "";

    const vlanName =
        document.getElementById(
            "automationVlanName"
        )?.value || "";

    const newHostname =
        document.getElementById(
            "automationNewHostname"
        )?.value || "";

    const domainName =
        document.getElementById(
            "automationDomainName"
        )?.value || "";

    const snmpCommunity =
        document.getElementById(
            "automationSnmpCommunity"
        )?.value || "";

    console.log(
        "SNMP COMMUNITY VALUE:",
        snmpCommunity
    );

    const syslogServer =
        document.getElementById(
            "automationSyslogServer"
        )?.value || "";

    const parentInterface =
        document.getElementById(
            "automationParentInterface"
        )?.value || "";

    const vdom =
        document.getElementById(
            "automationVdom"
        )?.value || "";


    if (selectBy === "all") {

        target = "all";

    } else if (selectBy === "ip") {

        target =
            targetInput?.value.trim()
            || "";

    } else {

        target =
            targetSelect?.value
            || "";
    }


    if (!selectBy) {
        message.textContent =
            "Seçim tipi belirleyin.";

        return;
    }


    if (
        selectBy !== "all" &&
        !target
    ) {
        message.textContent =
            "Lütfen bir hedef seçin.";

        return;
    }

    if (!operation) {
        message.textContent =
            "Lütfen bir operation seçin.";

        return;
    }


    message.textContent =
        "Dry Run hazırlanıyor...";


    const params =
        new URLSearchParams();

    params.set(
        "select_by",
        selectBy
    );

    params.set(
        "target",
        target || ""
    );

    params.set(
        "operation",
        operation
    );


    if (vlanId) {
        params.set(
            "vlan_id",
            vlanId
        );
    }

    if (vlanName) {
        params.set(
            "vlan_name",
            vlanName
        );
    }

    if (newHostname) {
        params.set(
            "new_hostname",
            newHostname
        );
    }

    if (domainName) {
        params.set(
            "domain_name",
            domainName
        );
    }

    if (snmpCommunity) {
        params.set(
            "snmp_community",
            snmpCommunity
        );
    }

    if (syslogServer) {
        params.set(
            "syslog_server",
            syslogServer
        );
    }

    if (parentInterface) {
        params.set(
            "parent_interface",
            parentInterface
        );
    }

    if (vdom) {
        params.set(
            "vdom",
            vdom
        );
    }


    const response =
        await fetch(
            `/api/automation/dry-run?${params}`
        );


    if (!response.ok) {
        throw new Error(
            `Dry Run HTTP ${response.status
            }`
        );
    }


    const data =
        await response.json();


    message.textContent =
        data.message || "—";


    if (
        data.status !== "SUCCESS"
    ) {
        preview.textContent =
            "Dry Run oluşturulamadı.";

        return;
    }


    const sections =
        [];


    for (
        const result
        of data.results || []
    ) {

        sections.push(
            [
                "========================================",
                `Device : ${result.hostname}`,
                `Vendor : ${result.vendor}`,
                `IP     : ${result.ip_address}`,
                `Status : ${result.status}`,

                result.status === "ERROR"
                    ? `Error  : ${result.message ?? "Bilinmeyen hata"}`
                    : "",

                result.status !== "ERROR"
                    ? `Change : ${result.change_required
                        ? "REQUIRED"
                        : "NO CHANGE"
                    }`
                    : "",

                result.change_plan?.message
                    ? `Plan   : ${result.change_plan.message}`
                    : "",
                "========================================",
                "",
                ...(result.commands || []),
            ]
                .filter(Boolean)
                .join("\n")
        );
    }


    preview.textContent =
        sections.join(
            "\n\n"
        );
}

function getAutomationTarget() {
    const typeSelect =
        document.getElementById(
            "automationTargetType"
        );

    const targetSelect =
        document.getElementById(
            "automationTargetSelect"
        );

    const targetInput =
        document.getElementById(
            "automationTargetInput"
        );

    const selectBy =
        typeSelect?.value || "";

    let target = "";

    if (selectBy === "all") {
        target = "all";

    } else if (selectBy === "ip") {
        target =
            targetInput?.value.trim()
            || "";

    } else {
        target =
            targetSelect?.value
            || "";
    }

    return {
        selectBy,
        target,
    };
}

async function runAutomationBackup() {
    const message =
        document.getElementById(
            "automationActionMessage"
        );

    const preview =
        document.getElementById(
            "automationPreviewContent"
        );

    const {
        selectBy,
        target,
    } = getAutomationTarget();

    const operation =
        document.getElementById(
            "automationOperation"
        )?.value || "";

    const vlanId =
        document.getElementById(
            "automationVlanId"
        )?.value || "";

    const vlanName =
        document.getElementById(
            "automationVlanName"
        )?.value || "";

    const newHostname =
        document.getElementById(
            "automationNewHostname"
        )?.value || "";

    const domainName =
        document.getElementById(
            "automationDomainName"
        )?.value || "";

    const snmpCommunity =
        document.getElementById(
            "automationSnmpCommunity"
        )?.value || "";

    const syslogServer =
        document.getElementById(
            "automationSyslogServer"
        )?.value || "";

    const parentInterface =
        document.getElementById(
            "automationParentInterface"
        )?.value || "";

    const vdom =
        document.getElementById(
            "automationVdom"
        )?.value || "";


    if (!selectBy) {
        message.textContent =
            "Seçim tipi belirleyin.";

        return;
    }


    if (
        selectBy !== "all" &&
        !target
    ) {
        message.textContent =
            "Lütfen bir hedef seçin.";

        return;
    }

    if (!operation) {
        message.textContent =
            "Lütfen bir operation seçin.";

        return;
    }


    message.textContent =
        "Backup alınıyor...";

    preview.textContent =
        "Cihaz konfigürasyonu okunuyor...";


    const params =
        new URLSearchParams(
            {
                select_by:
                    selectBy,

                target:
                    target || "",

            }
        );


    const response =
        await fetch(
            `/api/automation/backup?${params}`,
            {
                method: "POST",
            }
        );


    if (!response.ok) {
        throw new Error(
            `Backup HTTP ${response.status
            }`
        );
    }


    const data =
        await response.json();

    message.textContent =
        data.message || "—";


    const sections = [];


    for (
        const result
        of data.results || []
    ) {

        sections.push(
            [
                "========================================",
                `Device      : ${result.hostname ?? "—"}`,
                `Vendor      : ${result.vendor ?? "—"}`,
                `IP          : ${result.ip_address ?? "—"}`,
                `Backup      : ${result.status ?? "—"}`,
                `Backup File : ${result.backup_file ?? "—"}`,
                result.message
                    ? `Message     : ${result.message}`
                    : "",
                "========================================",
            ]
                .filter(Boolean)
                .join("\n")
        );
    }


    preview.textContent =
        sections.length
            ? sections.join(
                "\n\n"
            )
            : "Backup sonucu bulunamadı.";
}

function showDeployConfirmation() {

    return new Promise(
        (resolve) => {

            const modal =
                document.getElementById(
                    "deployConfirmModal"
                );

            const acceptButton =
                document.getElementById(
                    "deployConfirmAccept"
                );

            const cancelButton =
                document.getElementById(
                    "deployConfirmCancel"
                );

            const closeButton =
                document.getElementById(
                    "deployConfirmClose"
                );


            if (
                !modal ||
                !acceptButton ||
                !cancelButton ||
                !closeButton
            ) {
                resolve(false);
                return;
            }


            const cleanup = () => {

                modal.classList.remove(
                    "show"
                );

                acceptButton.removeEventListener(
                    "click",
                    accept
                );

                cancelButton.removeEventListener(
                    "click",
                    cancel
                );

                closeButton.removeEventListener(
                    "click",
                    cancel
                );

                modal.removeEventListener(
                    "click",
                    overlayClick
                );
            };


            const accept = () => {
                cleanup();
                resolve(true);
            };


            const cancel = () => {
                cleanup();
                resolve(false);
            };


            const overlayClick = (
                event
            ) => {

                if (
                    event.target === modal
                ) {
                    cancel();
                }
            };


            acceptButton.addEventListener(
                "click",
                accept
            );

            cancelButton.addEventListener(
                "click",
                cancel
            );

            closeButton.addEventListener(
                "click",
                cancel
            );

            modal.addEventListener(
                "click",
                overlayClick
            );


            modal.classList.add(
                "show"
            );
        }
    );
}

async function runAutomationDeploy() {
    const message =
        document.getElementById(
            "automationActionMessage"
        );

    const preview =
        document.getElementById(
            "automationPreviewContent"
        );

    const {
        selectBy,
        target,
    } = getAutomationTarget();

    const operation =
        document.getElementById(
            "automationOperation"
        )?.value || "";

    const vlanId =
        document.getElementById(
            "automationVlanId"
        )?.value || "";

    const vlanName =
        document.getElementById(
            "automationVlanName"
        )?.value || "";

    const newHostname =
        document.getElementById(
            "automationNewHostname"
        )?.value || "";

    const domainName =
        document.getElementById(
            "automationDomainName"
        )?.value || "";

    const snmpCommunity =
        document.getElementById(
            "automationSnmpCommunity"
        )?.value || "";

    const syslogServer =
        document.getElementById(
            "automationSyslogServer"
        )?.value || "";

    const parentInterface =
        document.getElementById(
            "automationParentInterface"
        )?.value || "";

    const vdom =
        document.getElementById(
            "automationVdom"
        )?.value || "";


    if (!selectBy) {
        message.textContent =
            "Seçim tipi belirleyin.";

        return;
    }


    if (
        selectBy !== "all" &&
        !target
    ) {
        message.textContent =
            "Lütfen bir hedef seçin.";

        return;
    }

    if (!operation) {
        message.textContent =
            "Lütfen bir operation seçin.";

        return;
    }

    const confirmed =
        await showDeployConfirmation();


    if (!confirmed) {

        message.textContent =
            "Deploy işlemi iptal edildi.";

        return;
    }

    message.textContent =
        "Deploy işlemi başlatılıyor...";

    preview.textContent =
        "Backup → Deploy → Verify işlemleri çalıştırılıyor...";


    const params =
        new URLSearchParams();

    params.set(
        "select_by",
        selectBy
    );

    params.set(
        "target",
        target || ""
    );

    params.set(
        "operation",
        operation
    );


    if (operation === "create_vlan") {

        if (vlanId) {
            params.set(
                "vlan_id",
                vlanId
            );
        }

        if (vlanName) {
            params.set(
                "vlan_name",
                vlanName
            );
        }

        if (parentInterface) {
            params.set(
                "parent_interface",
                parentInterface
            );
        }

        if (vdom) {
            params.set(
                "vdom",
                vdom
            );
        }
    }


    else if (
        operation === "change_hostname"
    ) {

        if (newHostname) {
            params.set(
                "new_hostname",
                newHostname
            );
        }
    }


    else if (
        operation === "enable_ssh"
    ) {

        if (domainName) {
            params.set(
                "domain_name",
                domainName
            );
        }
    }


    else if (
        operation === "configure_snmp"
    ) {

        if (snmpCommunity) {
            params.set(
                "snmp_community",
                snmpCommunity
            );
        }
    }


    else if (
        operation === "configure_syslog"
    ) {

        if (syslogServer) {
            params.set(
                "syslog_server",
                syslogServer
            );
        }
    }


    const response =
        await fetch(
            `/api/automation/deploy?${params}`,
            {
                method: "POST",
            }
        );


    if (!response.ok) {
        throw new Error(
            `Deploy HTTP ${response.status}`
        );
    }


    const data =
        await response.json();


    message.textContent =
        data.message || "—";


    const sections = [];


    for (
        const result
        of data.results || []
    ) {

        const rollbackCommands =
            result.rollback_commands || [];


        sections.push(
            [
                "========================================",
                `Device       : ${result.hostname ?? "—"}`,
                `Vendor       : ${result.vendor ?? "—"}`,
                `IP           : ${result.ip_address ?? "—"}`,
                `Deploy       : ${result.status ?? "—"}`,
                `Verification : ${result.verification_status ?? "—"}`,
                `Rollback     : ${result.rollback_status ?? "—"}`,
                `Backup File  : ${result.backup_file ?? "—"}`,

                result.verification_message
                    ? `Verify Msg   : ${result.verification_message}`
                    : "",

                result.message
                    ? `Message      : ${result.message}`
                    : "",

                rollbackCommands.length
                    ? ""
                    : "",

                rollbackCommands.length
                    ? "Rollback Commands:"
                    : "",

                ...rollbackCommands,

                "========================================",
            ]
                .filter(Boolean)
                .join("\n")
        );
    }


    preview.textContent =
        sections.length
            ? sections.join(
                "\n\n"
            )
            : "Deploy sonucu bulunamadı.";


    await Promise.all([
        loadLatestDeployment(),
        loadDeploymentHistory(),
    ]);
}

function initializeAutomationControls() {
    const typeSelect =
        document.getElementById(
            "automationTargetType"
        );

    const dryRunButton =
        document.getElementById(
            "automationDryRunButton"
        );

    const targetInput =
        document.getElementById(
            "automationTargetInput"
        );

    const backupButton =
        document.getElementById(
            "automationBackupButton"
        );

    const deployButton =
        document.getElementById(
            "automationDeployButton"
        );

    const operationSelect =
        document.getElementById(
            "automationOperation"
        );

    const targetSelect =
        document.getElementById(
            "automationTargetSelect"
        );


    if (typeSelect) {

        typeSelect.addEventListener(
            "change",
            () => {
                updateAutomationTargets();
                updateAutomationOperationFields();
            }
        );
    }

    if (targetInput) {

        targetInput.addEventListener(
            "input",
            () => {
                filterIpSuggestions();
                updateAutomationOperationFields();
            }
        );
    }

    if (backupButton) {

        backupButton.addEventListener(
            "click",
            () => {

                runAutomationBackup()
                    .catch(
                        (error) => {

                            console.error(
                                "Backup başarısız:",
                                error
                            );

                            const message =
                                document.getElementById(
                                    "automationActionMessage"
                                );

                            if (message) {
                                message.textContent =
                                    "Backup işlemi başarısız.";
                            }
                        }
                    );
            }
        );
    }

    if (deployButton) {

        deployButton.addEventListener(
            "click",
            () => {

                runAutomationDeploy()
                    .catch(
                        (error) => {

                            console.error(
                                "Deploy başarısız:",
                                error
                            );

                            const message =
                                document.getElementById(
                                    "automationActionMessage"
                                );

                            if (message) {
                                message.textContent =
                                    "Deploy işlemi başarısız.";
                            }
                        }
                    );
            }
        );
    }


    if (dryRunButton) {

        dryRunButton.addEventListener(
            "click",
            () => {

                runAutomationDryRun()
                    .catch(
                        (error) => {

                            console.error(
                                "Dry Run başarısız:",
                                error
                            );

                        }
                    );
            }
        );
    }

    if (operationSelect) {

        operationSelect.addEventListener(
            "change",
            updateAutomationOperationFields
        );
    }

    if (targetSelect) {

        targetSelect.addEventListener(
            "change",
            updateAutomationOperationFields
        );
    }
}

async function initializeAutomation() {

    initializeAutomationControls();

    try {

        await Promise.all([
            loadLatestDeployment(),
            loadDeploymentHistory(),
            loadAutomationDevices(),
        ]);

    } catch (error) {

        console.error(
            "Automation verileri yüklenemedi:",
            error
        );

    }
}

function filterIpSuggestions() {
    const input =
        document.getElementById(
            "automationTargetInput"
        );

    const suggestions =
        document.getElementById(
            "automationIpSuggestions"
        );

    if (!input || !suggestions) {
        return;
    }

    const query =
        input.value
            .trim()
            .toLowerCase();

    suggestions.innerHTML = "";

    if (!query) {
        suggestions.classList.remove(
            "show"
        );

        return;
    }

    const filtered =
        automationDevices.filter(
            (device) => {
                const ip =
                    String(
                        device.ip_address || ""
                    ).toLowerCase();

                const hostname =
                    String(
                        device.hostname || ""
                    ).toLowerCase();

                return (
                    ip.includes(query) ||
                    hostname.includes(query)
                );
            }
        );


    if (filtered.length === 0) {
        suggestions.innerHTML = `
            <div class="automation-ip-empty">
                Eşleşen cihaz bulunamadı
            </div>
        `;

        suggestions.classList.add(
            "show"
        );

        return;
    }


    for (const device of filtered) {

        const item =
            document.createElement(
                "button"
            );

        item.type = "button";

        item.className =
            "automation-ip-option";

        item.innerHTML = `
            <strong>
                ${device.ip_address}
            </strong>

            <span>
                ${device.hostname}
                ·
                ${device.vendor}
            </span>
        `;


        item.addEventListener(
            "click",
            () => {

                input.value =
                    device.ip_address;

                suggestions.innerHTML =
                    "";

                suggestions.classList.remove(
                    "show"
                );
            }
        );


        suggestions.appendChild(
            item
        );
    }


    suggestions.classList.add(
        "show"
    );
}


initializeAutomation();