let allDevices = [];


async function fetchDevices() {
    const response = await fetch(
        "/api/devices"
    );

    if (!response.ok) {
        throw new Error(
            `HTTP ${response.status}`
        );
    }

    const data = await response.json();

    allDevices = data.devices || [];

    updateDeviceStats(
        allDevices
    );

    renderDevices(
        allDevices
    );
}


function getMemoryPercent(system) {
    const memory =
        system?.memory || {};

    return (
        memory.usage_percent ??
        memory.percent ??
        null
    );
}


function getInterfaceValue(summary) {
    if (!summary?.total) {
        return "—";
    }

    return `${summary.up ?? 0}/${summary.total}`;
}


function createStatusBadge(status) {
    const normalized =
        (status || "UNKNOWN").toUpperCase();

    const className =
        normalized === "REACHABLE"
            ? "status-reachable"
            : "status-unreachable";

    return `
        <span class="status-badge ${className}">
            ${normalized}
        </span>
    `;
}

function formatVendor(vendor) {
    const normalized =
        (vendor || "")
            .toLowerCase();

    const names = {
        cisco: "Cisco",
        huawei: "Huawei",
        fortigate: "FortiGate",
        fortinet: "Fortinet",
    };

    return (
        names[normalized]
        || vendor
        || "—"
    );
}

function renderDevices(devices) {
    const tbody =
        document.getElementById(
            "devicesPageTable"
        );

    tbody.innerHTML = "";

    for (const item of devices) {
        const device =
            item.device || {};

        const system =
            item.system || {};

        const interfaces =
            item.interface_summary || {};

        const row =
            document.createElement("tr");

        row.addEventListener(
            "click",
            () => {
                const hostname =
                    device.hostname;

                if (!hostname) {
                    return;
                }

                window.location.href =
                    `/devices/${encodeURIComponent(
                        hostname
                    )}`;
            }
        );

        row.className =
            "device-row";

        row.innerHTML = `
            <td>
                <strong>
                    ${device.hostname ?? "—"}
                </strong>
            </td>

            <td>
                ${formatVendor(
            device.vendor
        )}
            </td>

            <td>
                ${device.ip_address ?? "—"}
            </td>

            <td>
                ${createStatusBadge(
            device.status
        )}
            </td>

            <td>
                ${system.cpu_percent ??
            "—"
            }
            </td>

            <td>
                ${getMemoryPercent(system) ??
            "—"
            }
            </td>

            <td>
                ${getInterfaceValue(
                interfaces
            )}
            </td>

            <td>
                ${formatDateTime(
                item.timestamp
            )}
            </td>
        `;

        tbody.appendChild(
            row
        );
    }
}


function applyFilters() {
    const search =
        document.getElementById(
            "deviceSearch"
        ).value.toLowerCase();

    const vendor =
        document.getElementById(
            "vendorFilter"
        ).value.toLowerCase();

    const status =
        document.getElementById(
            "statusFilter"
        ).value.toUpperCase();

    const filtered =
        allDevices.filter(
            (item) => {
                const device =
                    item.device || {};

                const hostname =
                    (device.hostname || "")
                        .toLowerCase();

                const ip =
                    (device.ip_address || "")
                        .toLowerCase();

                const deviceVendor =
                    (device.vendor || "")
                        .toLowerCase();

                const deviceStatus =
                    (device.status || "")
                        .toUpperCase();

                const matchesSearch =
                    hostname.includes(search)
                    || ip.includes(search);

                const matchesVendor =
                    !vendor
                    || deviceVendor.includes(
                        vendor
                    );

                const matchesStatus =
                    !status
                    || deviceStatus === status;

                return (
                    matchesSearch
                    && matchesVendor
                    && matchesStatus
                );
            }
        );

    renderDevices(
        filtered
    );
}


document
    .getElementById("deviceSearch")
    .addEventListener(
        "input",
        applyFilters
    );


document
    .getElementById("vendorFilter")
    .addEventListener(
        "change",
        applyFilters
    );


document
    .getElementById("statusFilter")
    .addEventListener(
        "change",
        applyFilters
    );


fetchDevices().catch(
    (error) => {
        console.error(
            "Devices yüklenemedi:",
            error
        );
    }
);

function formatDateTime(value) {
    if (!value) {
        return "—";
    }

    const date =
        new Date(value);

    if (
        Number.isNaN(
            date.getTime()
        )
    ) {
        return value;
    }

    return date.toLocaleString(
        "tr-TR",
        {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
        }
    );
}

function updateDeviceStats(devices) {
    const total =
        devices.length;

    const reachable =
        devices.filter(
            (item) =>
                (
                    item.device?.status
                    || ""
                ).toUpperCase()
                === "REACHABLE"
        ).length;

    const unreachable =
        devices.filter(
            (item) =>
                (
                    item.device?.status
                    || ""
                ).toUpperCase()
                === "UNREACHABLE"
        ).length;

    const vendors =
        new Set(
            devices
                .map(
                    (item) =>
                        item.device
                            ?.vendor
                )
                .filter(Boolean)
        ).size;

    document.getElementById(
        "statTotalDevices"
    ).textContent = total;

    document.getElementById(
        "statReachable"
    ).textContent = reachable;

    document.getElementById(
        "statUnreachable"
    ).textContent = unreachable;

    document.getElementById(
        "statVendors"
    ).textContent = vendors;
}