function initializeSettingsTabs() {

    const buttons =
        document.querySelectorAll(
            ".device-tab"
        );

    const contents =
        document.querySelectorAll(
            ".device-tab-content"
        );

    for (const button of buttons) {

        button.addEventListener(
            "click",
            () => {

                const tabName =
                    button.dataset.tab;

                for (const item of buttons) {
                    item.classList.remove(
                        "active"
                    );
                }

                for (const content of contents) {
                    content.classList.remove(
                        "active"
                    );
                }

                button.classList.add(
                    "active"
                );

                document
                    .getElementById(
                        `tab-${tabName}`
                    )
                    ?.classList.add(
                        "active"
                    );
            }
        );
    }
}


function createInterfaceStatusBadge(
    status
) {

    const normalized =
        String(
            status || "UNKNOWN"
        ).toUpperCase();

    const className =
        normalized === "UP"
            ? "status-reachable"
            : "status-unreachable";

    return `
        <span class="status-badge ${className}">
            ${normalized}
        </span>
    `;
}


function createSeveritySelect(
    interfaceName,
    severity
) {

    const normalized =
        String(
            severity || "WARNING"
        ).toUpperCase();

    return `
        <select
            class="interface-severity-select"
            data-interface="${interfaceName}"
        >
            <option
                value="CRITICAL"
                ${normalized === "CRITICAL"
            ? "selected"
            : ""
        }
            >
                Critical
            </option>

            <option
                value="WARNING"
                ${normalized === "WARNING"
            ? "selected"
            : ""
        }
            >
                Warning
            </option>

            <option
                value="DISABLED"
                ${normalized === "DISABLED"
            ? "selected"
            : ""
        }
            >
                Disabled
            </option>
        </select>
    `;
}


function renderInterfacePolicy(
    data
) {

    const tbody =
        document.getElementById(
            "interfacePolicyTable"
        );

    const deviceLabel =
        document.getElementById(
            "selectedSettingsDevice"
        );

    const saveButton =
        document.getElementById(
            "saveInterfacePolicyButton"
        );

    if (!tbody) {
        return;
    }

    const interfaces =
        data.interfaces || [];

    tbody.innerHTML = "";

    if (deviceLabel) {

        const device =
            data.device || {};

        deviceLabel.textContent =
            `${device.hostname ?? "—"} | ` +
            `${device.ip_address ?? "—"} | ` +
            `${device.vendor ?? "—"}`;
    }

    if (!interfaces.length) {

        tbody.innerHTML = `
            <tr>
                <td
                    colspan="3"
                    style="
                        text-align:center;
                        padding:28px;
                        opacity:0.7;
                    "
                >
                    No physical interfaces found.
                </td>
            </tr>
        `;

        if (saveButton) {
            saveButton.disabled = true;
        }

        return;
    }

    for (const item of interfaces) {

        const row =
            document.createElement(
                "tr"
            );

        row.innerHTML = `
            <td>
                <strong>
                    ${item.name ?? "—"}
                </strong>
            </td>

            <td>
                ${createInterfaceStatusBadge(
            item.status
        )}
            </td>

            <td>
                ${createSeveritySelect(
            item.name,
            item.severity
        )}
            </td>
        `;

        tbody.appendChild(
            row
        );
    }

    if (saveButton) {
        saveButton.disabled = false;
    }
}


async function loadSettingsDevices() {

    const response =
        await fetch(
            "/api/settings/devices"
        );

    if (!response.ok) {
        throw new Error(
            `Settings devices HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    const select =
        document.getElementById(
            "settingsDeviceSelect"
        );

    if (!select) {
        return;
    }

    select.innerHTML = `
        <option value="">
            Select device
        </option>
    `;

    for (const device of data.devices || []) {

        const option =
            document.createElement(
                "option"
            );

        option.value =
            device.hostname ?? "";

        option.textContent =
            `${device.hostname ?? "—"} - ` +
            `${device.ip_address ?? "—"} - ` +
            `${device.vendor ?? "—"}`;

        select.appendChild(
            option
        );
    }
}


async function loadSelectedDeviceInterfaces() {

    const select =
        document.getElementById(
            "settingsDeviceSelect"
        );

    if (!select) {
        return;
    }

    const deviceKey =
        select.value;

    if (!deviceKey) {
        return;
    }

    const response =
        await fetch(
            `/api/settings/interfaces/${encodeURIComponent(
                deviceKey
            )}`
        );

    if (!response.ok) {
        throw new Error(
            `Settings interfaces HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    renderInterfacePolicy(
        data
    );
}
function collectInterfacePolicy() {

    const select =
        document.getElementById(
            "settingsDeviceSelect"
        );

    if (!select) {
        return null;
    }

    const deviceKey =
        select.value;

    if (!deviceKey) {
        return null;
    }

    const severitySelects =
        document.querySelectorAll(
            ".interface-severity-select"
        );

    const interfaces = {};

    for (const item of severitySelects) {

        const interfaceName =
            item.dataset.interface;

        if (!interfaceName) {
            continue;
        }

        interfaces[
            interfaceName
        ] = item.value;
    }

    return {
        device_key: deviceKey,
        interfaces: interfaces,
    };
}


async function saveInterfacePolicy() {

    const payload =
        collectInterfacePolicy();

    const message =
        document.getElementById(
            "interfacePolicyMessage"
        );

    if (!payload) {

        if (message) {
            message.textContent =
                "Select a device first.";
        }

        return;
    }

    const response =
        await fetch(
            "/api/settings/interface-policy",
            {
                method: "PUT",

                headers: {
                    "Content-Type":
                        "application/json",
                },

                body:
                    JSON.stringify(
                        payload
                    ),
            }
        );

    if (!response.ok) {

        if (message) {
            message.textContent =
                "Interface policy could not be saved.";
        }

        throw new Error(
            `Interface policy HTTP ${response.status}`
        );
    }

    if (message) {
        message.textContent =
            "Interface alert policy saved successfully.";
    }

    await loadSelectedDeviceInterfaces();
}


function initializeInterfacePolicyControls() {

    const loadButton =
        document.getElementById(
            "loadSettingsInterfacesButton"
        );

    const saveButton =
        document.getElementById(
            "saveInterfacePolicyButton"
        );


    loadButton?.addEventListener(
        "click",
        async () => {

            try {

                await loadSelectedDeviceInterfaces();

            } catch (error) {

                console.error(
                    "Interface policy load error:",
                    error
                );
            }
        }
    );


    saveButton?.addEventListener(
        "click",
        async () => {

            try {

                await saveInterfacePolicy();

            } catch (error) {

                console.error(
                    "Interface policy save error:",
                    error
                );
            }
        }
    );
}
async function loadAlertPolicy() {

    const response =
        await fetch(
            "/api/alerts/policy"
        );

    if (!response.ok) {
        throw new Error(
            `Alert policy HTTP ${response.status}`
        );
    }

    const policy =
        await response.json();

    const cpuInput =
        document.getElementById(
            "alertCpuThreshold"
        );

    const memoryInput =
        document.getElementById(
            "alertMemoryThreshold"
        );

    const bandwidthInput =
        document.getElementById(
            "alertBandwidthThreshold"
        );

    const errorInput =
        document.getElementById(
            "alertInterfaceErrorThreshold"
        );

    const criticalToggle =
        document.getElementById(
            "alertCriticalInterfacesEnabled"
        );


    if (cpuInput) {
        cpuInput.value =
            policy.cpu_threshold ?? 80;
    }

    if (memoryInput) {
        memoryInput.value =
            policy.memory_threshold ?? 90;
    }

    if (bandwidthInput) {
        bandwidthInput.value =
            policy.bandwidth_threshold ?? 80;
    }

    if (errorInput) {
        errorInput.value =
            policy.interface_error_threshold ?? 1;
    }

    if (criticalToggle) {
        criticalToggle.checked =
            Boolean(
                policy
                    .critical_interface_alerts_enabled
            );
    }
}


async function saveAlertPolicy() {

    const cpuInput =
        document.getElementById(
            "alertCpuThreshold"
        );

    const memoryInput =
        document.getElementById(
            "alertMemoryThreshold"
        );

    const bandwidthInput =
        document.getElementById(
            "alertBandwidthThreshold"
        );

    const errorInput =
        document.getElementById(
            "alertInterfaceErrorThreshold"
        );

    const criticalToggle =
        document.getElementById(
            "alertCriticalInterfacesEnabled"
        );

    const message =
        document.getElementById(
            "alertPolicyMessage"
        );


    const payload = {

        cpu_threshold:
            Number(
                cpuInput?.value
            ),

        memory_threshold:
            Number(
                memoryInput?.value
            ),

        bandwidth_threshold:
            Number(
                bandwidthInput?.value
            ),

        interface_error_threshold:
            Number(
                errorInput?.value
            ),

        critical_interface_alerts_enabled:
            Boolean(
                criticalToggle?.checked
            ),
    };


    const response =
        await fetch(
            "/api/alerts/policy",
            {
                method: "PUT",

                headers: {
                    "Content-Type":
                        "application/json",
                },

                body:
                    JSON.stringify(
                        payload
                    ),
            }
        );


    if (!response.ok) {

        if (message) {
            message.textContent =
                "Policy could not be saved.";
        }

        return;
    }


    if (message) {
        message.textContent =
            "Alert policy saved successfully.";
    }

    await loadAlertPolicy();
}


function initializeAlertPolicyControls() {

    const button =
        document.getElementById(
            "saveAlertPolicyButton"
        );

    button?.addEventListener(
        "click",
        async () => {

            try {

                await saveAlertPolicy();

            } catch (error) {

                console.error(
                    "Alert policy save error:",
                    error
                );
            }
        }
    );
}

async function initializeSettings() {

    initializeSettingsTabs();
    initializeInterfacePolicyControls();
    initializeAlertPolicyControls();

    try {
        await Promise.all([
            loadSettingsDevices(),
            loadAlertPolicy(),
        ]);
    } catch (error) {
        console.error(
            "Settings initialization error:",
            error
        );
    }
}


initializeSettings();
