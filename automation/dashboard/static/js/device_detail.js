let allInterfaces = [];
let selectedGraphHours = 6;
let graphHistory = [];
let cpuChart = null;
let memoryChart = null;


function filterHistoryByHours(
    history,
    hours
) {
    if (!history.length) {
        return [];
    }

    const newestTimestamp =
        Math.max(
            ...history.map(
                (item) =>
                    new Date(
                        item.timestamp
                    ).getTime()
            )
        );

    const rangeStart =
        newestTimestamp -
        hours * 60 * 60 * 1000;

    return history.filter(
        (item) => {
            const timestamp =
                new Date(
                    item.timestamp
                ).getTime();

            return (
                timestamp >= rangeStart
            );
        }
    );
}

function updateInterfaceSummary(summary) {
    document.getElementById(
        "interfaceTotal"
    ).textContent =
        summary.total ?? 0;

    document.getElementById(
        "interfaceUp"
    ).textContent =
        summary.up ?? 0;

    document.getElementById(
        "interfaceDown"
    ).textContent =
        summary.down ?? 0;
}


function createInterfaceStatusBadge(status) {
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


function formatMbps(value) {
    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }

    return `${Number(value).toFixed(2)} Mbps`;
}


function formatPercent(value) {
    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }

    return `${Number(value).toFixed(2)}%`;
}

function formatUptime(value) {
    if (!value) {
        return "—";
    }

    return value
        .replace(/(\d+)\s*gün/g, "$1d")
        .replace(/(\d+)\s*saat/g, "$1h")
        .replace(/(\d+)\s*dakika/g, "$1m")
        .replace(/(\d+)\s*saniye/g, "$1s");
}
function formatDateTime(value) {
    if (!value) {
        return "—";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "—";
    }

    const day = String(
        date.getDate()
    ).padStart(2, "0");

    const month = String(
        date.getMonth() + 1
    ).padStart(2, "0");

    const year =
        date.getFullYear();

    const hour = String(
        date.getHours()
    ).padStart(2, "0");

    const minute = String(
        date.getMinutes()
    ).padStart(2, "0");

    const second = String(
        date.getSeconds()
    ).padStart(2, "0");

    return `${day}.${month}.${year} ${hour}:${minute}:${second}`;
}

function formatGraphTime(value) {
    if (!value) {
        return "";
    }

    const date =
        new Date(value);

    if (
        Number.isNaN(
            date.getTime()
        )
    ) {
        return "";
    }

    const day =
        String(
            date.getDate()
        ).padStart(
            2,
            "0"
        );

    const month =
        String(
            date.getMonth() + 1
        ).padStart(
            2,
            "0"
        );

    const hour =
        String(
            date.getHours()
        ).padStart(
            2,
            "0"
        );

    const minute =
        String(
            date.getMinutes()
        ).padStart(
            2,
            "0"
        );

    return `${day}.${month} ${hour}:${minute}`;
}


function createUsageChart(
    canvasId,
    label,
    labels,
    values
) {
    const canvas =
        document.getElementById(
            canvasId
        );

    if (!canvas) {
        return null;
    }

    return new Chart(
        canvas,
        {
            type: "line",

            data: {
                labels: labels,

                datasets: [
                    {
                        label: label,
                        data: values,

                        borderWidth: 3,

                        tension: 0.35,

                        pointRadius: 2,

                        pointHoverRadius: 6,

                        fill: true,

                        backgroundColor:
                            "rgba(11, 201, 68, 0.42)",

                        borderColor:
                            "rgba(6, 37, 60, 0.76)",
                    },
                ],
            },

            options: {
                responsive: true,

                maintainAspectRatio:
                    false,

                interaction: {
                    intersect: false,
                    mode: "index",
                },

                scales: {
                    y: {
                        beginAtZero: true,
                        min: 0,
                        max: 100,

                        ticks: {
                            callback:
                                function (
                                    value
                                ) {
                                    return `${value}%`;
                                },
                        },
                    },
                },

                plugins: {
                    legend: {
                        display: false,
                    },

                    tooltip: {
                        callbacks: {
                            label:
                                function (
                                    context
                                ) {
                                    return `${label}: ${context.parsed.y}%`;
                                },
                        },
                    },
                },
            },
        }
    );
}


function renderInterfaces(interfaces) {
    const tbody =
        document.getElementById(
            "interfaceTableBody"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    if (interfaces.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td
                    colspan="7"
                    style="
                        text-align: center;
                        padding: 30px;
                        opacity: 0.7;
                    "
                >
                    Bu filtreye uygun interface bulunamadı.
                </td>
            </tr>
        `;

        return;
    }

    for (const item of interfaces) {
        const bandwidth =
            item.bandwidth || {};

        const errors =
            item.errors || {};

        const totalErrors =
            errors.total_delta ?? 0;

        const row =
            document.createElement("tr");

        row.className =
            "device-row";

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
                ${bandwidth.capacity_mbps !== null &&
                bandwidth.capacity_mbps !== undefined
                ? `${bandwidth.capacity_mbps} Mbps`
                : "—"
            }
            </td>

            <td>
                ${formatMbps(
                bandwidth.in_mbps
            )}
            </td>

            <td>
                ${formatMbps(
                bandwidth.out_mbps
            )}
            </td>

            <td>
                ${formatPercent(
                bandwidth.utilization_percent
            )}
            </td>

            <td>
                ${totalErrors > 0
                ? `
                            <span class="interface-error">
                                ${totalErrors}
                            </span>
                        `
                : `
                            <span class="interface-ok">
                                0
                            </span>
                        `
            }
            </td>
        `;

        tbody.appendChild(row);
    }
}


function applyInterfaceFilters() {
    const searchElement =
        document.getElementById(
            "interfaceSearch"
        );

    const statusElement =
        document.getElementById(
            "interfaceStatusFilter"
        );

    const search =
        String(
            searchElement?.value || ""
        )
            .trim()
            .toLowerCase();

    const status =
        String(
            statusElement?.value || ""
        )
            .trim()
            .toUpperCase();

    const filtered =
        allInterfaces.filter(
            (item) => {
                const name =
                    String(
                        item.name || ""
                    ).toLowerCase();

                const itemStatus =
                    String(
                        item.status || ""
                    ).toUpperCase();

                const matchesSearch =
                    search === "" ||
                    name.includes(search);

                const matchesStatus =
                    status === "" ||
                    itemStatus === status;

                return (
                    matchesSearch &&
                    matchesStatus
                );
            }
        );

    renderInterfaces(filtered);
}


async function loadDeviceDetail() {
    const pathParts =
        window.location.pathname
            .split("/")
            .filter(Boolean);

    const hostname =
        decodeURIComponent(
            pathParts[
            pathParts.length - 1
            ]
        );

    const response =
        await fetch(
            `/api/devices/${encodeURIComponent(
                hostname
            )
            }`
        );

    if (!response.ok) {
        throw new Error(
            `HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    if (data.error) {
        throw new Error(
            data.error
        );
    }

    const device =
        data.device || {};

    const system =
        data.system || {};

    const interfaceSummary =
        data.interface_summary || {};

    allInterfaces =
        data.interfaces || [];


    document.getElementById(
        "vendor"
    ).textContent =
        device.vendor || "—";


    document.getElementById(
        "ip"
    ).textContent =
        device.ip_address || "—";


    document.getElementById(
        "cpu"
    ).textContent =
        system.cpu_percent !== null &&
            system.cpu_percent !== undefined
            ? `${system.cpu_percent}%`
            : "—";


    const memory =
        system.memory || {};

    const memoryPercent =
        memory.usage_percent ??
        memory.percent ??
        null;


    document.getElementById(
        "memory"
    ).textContent =
        memoryPercent !== null
            ? `${memoryPercent}%`
            : "—";


    document.getElementById(
        "interfaces"
    ).textContent =
        interfaceSummary.total !== null &&
            interfaceSummary.total !== undefined
            ? `${interfaceSummary.up ?? 0
            }/${interfaceSummary.total
            }`
            : "—";


    document.getElementById(
        "status"
    ).textContent =
        device.status || "—";

    document.getElementById(
        "uptime"
    ).textContent =
        formatUptime(
            system.uptime
        );


    document.getElementById(
        "lastPoll"
    ).textContent =
        formatDateTime(
            data.timestamp
        );

    document.getElementById(
        "latestCpu"
    ).textContent =
        system.cpu_percent !== null &&
            system.cpu_percent !== undefined
            ? `${system.cpu_percent}%`
            : "—";


    document.getElementById(
        "latestMemory"
    ).textContent =
        memoryPercent !== null
            ? `${memoryPercent}%`
            : "—";


    document.getElementById(
        "latestUptime"
    ).textContent =
        formatUptime(
            system.uptime
        );


    document.getElementById(
        "latestStatus"
    ).textContent =
        device.status || "—";


    document.getElementById(
        "latestInterfacesUp"
    ).textContent =
        interfaceSummary.up ?? "—";


    document.getElementById(
        "latestInterfacesDown"
    ).textContent =
        interfaceSummary.down ?? "—";


    document.getElementById(
        "latestInterfacesTotal"
    ).textContent =
        interfaceSummary.total ?? "—";


    document.getElementById(
        "latestLastPoll"
    ).textContent =
        formatDateTime(
            data.timestamp
        );


    /* =========================
       INVENTORY
       ========================= */

    console.log("INVENTORY DEBUG", {
        device: device,
        system: system,
        inventoryHostname:
            document.getElementById(
                "inventoryHostname"
            ),
        inventoryModel:
            document.getElementById(
                "inventoryModel"
            ),
    });

    document.getElementById(
        "inventoryHostname"
    ).textContent =
        device.hostname || "—";

    document.getElementById(
        "inventoryVendor"
    ).textContent =
        device.vendor || "—";

    document.getElementById(
        "inventoryIp"
    ).textContent =
        device.ip_address || "—";

    document.getElementById(
        "inventoryModel"
    ).textContent =
        system.model || "—";

    document.getElementById(
        "inventoryOs"
    ).textContent =
        system.os_version || "—";

    document.getElementById(
        "inventorySerial"
    ).textContent =
        system.serial_number || "—";

    console.log(
        "YAZILDIKTAN SONRA:",
        document.getElementById("inventoryHostname").textContent,
        document.getElementById("inventoryModel").textContent,
        document.getElementById("inventoryOs").textContent,
        document.getElementById("inventorySerial").textContent
    );


    /* =========================
       INTERFACES
       ========================= */


    updateInterfaceSummary(
        interfaceSummary
    );

    applyInterfaceFilters();
}


function initializeInterfaceControls() {
    const search =
        document.getElementById(
            "interfaceSearch"
        );

    const status =
        document.getElementById(
            "interfaceStatusFilter"
        );

    if (search) {
        search.addEventListener(
            "input",
            applyInterfaceFilters
        );
    }

    if (status) {
        status.addEventListener(
            "change",
            applyInterfaceFilters
        );
    }
}

function filterHistoryByHours(
    history,
    hours
) {
    if (!history.length) {
        return [];
    }

    const newestTimestamp =
        Math.max(
            ...history.map(
                (item) =>
                    new Date(
                        item.timestamp
                    ).getTime()
            )
        );

    const startTimestamp =
        newestTimestamp -
        hours * 60 * 60 * 1000;

    return history.filter(
        (item) =>
            new Date(
                item.timestamp
            ).getTime() >= startTimestamp
    );
}

function renderHistoryCharts() {
    const history =
        filterHistoryByHours(
            graphHistory,
            selectedGraphHours
        );

    const cpuHistory =
        history.filter(
            (item) =>
                item.cpu_percent !== null &&
                item.cpu_percent !== undefined
        );

    const memoryHistory =
        history.filter(
            (item) =>
                item.memory_percent !== null &&
                item.memory_percent !== undefined
        );

    const cpuLabels =
        cpuHistory.map(
            (item) =>
                formatGraphTime(
                    item.timestamp
                )
        );

    const cpuValues =
        cpuHistory.map(
            (item) =>
                Number(
                    item.cpu_percent
                )
        );

    const memoryLabels =
        memoryHistory.map(
            (item) =>
                formatGraphTime(
                    item.timestamp
                )
        );

    const memoryValues =
        memoryHistory.map(
            (item) =>
                Number(
                    item.memory_percent
                )
        );

    if (cpuChart) {
        cpuChart.destroy();
    }

    if (memoryChart) {
        memoryChart.destroy();
    }

    cpuChart =
        createUsageChart(
            "cpuChart",
            "CPU",
            cpuLabels,
            cpuValues
        );

    memoryChart =
        createUsageChart(
            "memoryChart",
            "Memory",
            memoryLabels,
            memoryValues
        );

    document.getElementById(
        "graphCpuCurrent"
    ).textContent =
        cpuValues.length
            ? `${cpuValues[cpuValues.length - 1]}%`
            : "—";

    document.getElementById(
        "graphMemoryCurrent"
    ).textContent =
        memoryValues.length
            ? `${memoryValues[memoryValues.length - 1]}%`
            : "—";
}

async function loadDeviceHistory() {
    const pathParts =
        window.location.pathname
            .split("/")
            .filter(Boolean);

    const hostname =
        decodeURIComponent(
            pathParts[
            pathParts.length - 1
            ]
        );

    const response =
        await fetch(
            `/api/devices/${encodeURIComponent(
                hostname
            )
            }/history`
        );

    if (!response.ok) {
        throw new Error(
            `History HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    graphHistory =
        data.history || [];

    renderHistoryCharts();
}

function initializeGraphRangeButtons() {
    const buttons =
        document.querySelectorAll(
            ".graph-range-button"
        );

    for (const button of buttons) {
        button.addEventListener(
            "click",
            () => {
                selectedGraphHours =
                    Number(
                        button.dataset.hours
                    );

                for (
                    const item of buttons
                ) {
                    item.classList.remove(
                        "active"
                    );
                }

                button.classList.add(
                    "active"
                );

                renderHistoryCharts();
            }
        );
    }
}

async function initializeDeviceDetail() {
    initializeInterfaceControls();
    initializeGraphRangeButtons();

    try {
        await loadDeviceDetail();

        await loadDeviceHistory();

    } catch (error) {
        console.error(
            "Device detail yüklenemedi:",
            error
        );
    }
}


function initializeDeviceTabs() {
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

                for (
                    const item
                    of buttons
                ) {
                    item.classList.remove(
                        "active"
                    );
                }

                for (
                    const content
                    of contents
                ) {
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

initializeDeviceTabs();
initializeDeviceDetail();