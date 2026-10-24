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
        return "—";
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

    const year =
        date.getFullYear();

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

    return (
        `${day}.${month}.${year} ` +
        `${hour}:${minute}`
    );
}


function createStatusBadge(
    status
) {
    const normalized =
        String(
            status || "UNKNOWN"
        ).toUpperCase();

    const className =
        normalized === "REACHABLE" ||
            normalized === "ACTIVE"
            ? "status-reachable"
            : "status-unreachable";

    return `
        <span class="status-badge ${className}">
            ${normalized}
        </span>
    `;
}


function formatPercent(value) {
    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }

    return `${value}%`;
}


function renderMonitoringDevices(
    devices
) {
    const tbody =
        document.getElementById(
            "monitoringDeviceTable"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    for (const item of devices) {
        const device =
            item.device || {};

        const system =
            item.system || {};

        const memory =
            system.memory || {};

        const interfaces =
            item.interface_summary || {};

        const row =
            document.createElement(
                "tr"
            );

        row.className =
            "device-row";

        row.addEventListener(
            "click",
            () => {
                if (
                    !device.hostname
                ) {
                    return;
                }

                window.location.href =
                    `/devices/${encodeURIComponent(
                        device.hostname
                    )
                    }`;
            }
        );

        row.innerHTML = `
            <td>
                <strong>
                    ${device.hostname ?? "—"}
                </strong>
            </td>

            <td>
                ${device.vendor ?? "—"}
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
                ${formatPercent(
            system.cpu_percent
        )}
            </td>

            <td>
                ${formatPercent(
            memory.usage_percent
        )}
            </td>

            <td>
                ${interfaces.total !== undefined
                ? `${interfaces.up ?? 0
                }/${interfaces.total
                }`
                : "—"
            }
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


function renderMonitoringPolicy(
    policy
) {
    const container =
        document.getElementById(
            "monitoringPolicy"
        );

    if (!container) {
        return;
    }

    const collectors =
        policy.collectors || {};

    container.innerHTML = "";

    const items = [
        {
            label: "Reachability",
            data:
                collectors.reachability,
        },
        {
            label: "Interface Status",
            data:
                collectors.interface_status,
        },
        {
            label: "CPU",
            data:
                collectors.cpu,
        },
        {
            label: "Memory",
            data:
                collectors.memory,
        },
        {
            label: "Bandwidth",
            data:
                collectors.bandwidth,
        },
        {
            label: "Interface Errors",
            data:
                collectors.interface_errors,
        },
    ];

    for (const item of items) {
        const data =
            item.data || {};

        const element =
            document.createElement(
                "div"
            );

        element.className =
            "latest-data-item";

        element.innerHTML = `
            <span class="latest-data-label">
                ${item.label}
            </span>

            <strong>
                ${data.enabled
                ? `${data.interval_seconds
                } sec`
                : "Disabled"
            }
            </strong>
        `;

        container.appendChild(
            element
        );
    }
}


async function loadMonitoringStatus() {
    const response =
        await fetch(
            "/api/monitoring/status"
        );

    if (!response.ok) {
        throw new Error(
            `Monitoring status HTTP ${response.status
            }`
        );
    }

    const data =
        await response.json();

    const summary =
        data.summary || {};

    const lastRun =
        data.last_run || {};


    document.getElementById(
        "monitoringTotalDevices"
    ).textContent =
        summary.total_devices ??
        data.devices?.length ??
        0;

    document.getElementById(
        "monitoringReachable"
    ).textContent =
        summary.reachable ?? 0;


    document.getElementById(
        "monitoringUnreachable"
    ).textContent =
        summary.unreachable ?? 0;


    document.getElementById(
        "monitoringLastRun"
    ).textContent =
        formatDateTime(
            lastRun.finished_at ??
            data.timestamp
        );

    document.getElementById(
        "monitoringActiveAlerts"
    ).textContent =
        summary.total_alerts ?? 0;


    renderMonitoringDevices(
        data.devices || []
    );
}


async function loadMonitoringPolicy() {
    const response =
        await fetch(
            "/api/monitoring/policy"
        );

    if (!response.ok) {
        throw new Error(
            `Monitoring policy HTTP ${response.status
            }`
        );
    }

    const policy =
        await response.json();



    renderMonitoringPolicy(
        policy
    );
}

function renderMonitoringRuns(
    runs
) {
    const tbody =
        document.getElementById(
            "monitoringRunsTable"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    if (!runs.length) {
        tbody.innerHTML = `
            <tr>
                <td
                    colspan="8"
                    style="
                        text-align: center;
                        padding: 28px;
                        opacity: 0.7;
                    "
                >
                    No monitoring run history.
                </td>
            </tr>
        `;

        return;
    }

    for (const run of runs) {
        const row =
            document.createElement(
                "tr"
            );

        const unreachable =
            Number(
                run.unreachable ?? 0
            );

        const alerts =
            Number(
                run.total_alerts ?? 0
            );

        const healthClass =
            unreachable > 0 ||
                alerts > 0
                ? "status-unreachable"
                : "status-reachable";

        row.innerHTML = `
            <td>
                ${formatDateTime(
            run.finished_at
        )}
            </td>

            <td>
                <span
                    class="status-badge ${healthClass}"
                >
                    ${run.status ?? "—"}
                </span>
            </td>

            <td>
                ${run.profile ?? "—"}
            </td>

            <td>
                ${run.total_devices ?? 0}
            </td>

            <td>
                ${run.reachable ?? 0}
            </td>

            <td>
                ${run.unreachable ?? 0}
            </td>

            <td>
                ${run.total_alerts ?? 0}
            </td>

            <td>
                ${run.duration_seconds !==
                null &&
                run.duration_seconds !==
                undefined
                ? `${Number(
                    run.duration_seconds
                ).toFixed(1)
                } sec`
                : "—"
            }
            </td>
        `;

        tbody.appendChild(
            row
        );
    }
}

async function loadMonitoringRuns() {
    const response =
        await fetch(
            "/api/monitoring/runs?limit=10"
        );

    if (!response.ok) {
        throw new Error(
            `Monitoring runs HTTP ${response.status
            }`
        );
    }

    const data =
        await response.json();

    renderMonitoringRuns(
        data.runs || []
    );
}

async function initializeMonitoring() {
    try {

        initializeMonitoringControls();

        await Promise.all([
            loadMonitoringStatus(),
            loadMonitoringPolicy(),
            loadMonitoringRuns(),
            loadMonitoringServiceStatus(),
        ]);

        startMonitoringAutoRefresh();

    } catch (error) {
        console.error(
            "Monitoring sayfası yüklenemedi:",
            error
        );
    }
}

function formatIntervalSeconds(
    seconds
) {
    const value =
        Number(seconds || 0);

    if (value >= 60) {
        return `${value / 60} min`;
    }

    return `${value} sec`;
}


async function loadMonitoringServiceStatus() {

    const response =
        await fetch(
            "/api/monitoring/service-status"
        );

    if (!response.ok) {
        throw new Error(
            `Monitoring service status HTTP ${response.status
            }`
        );
    }

    const data =
        await response.json();


    const statusElement =
        document.getElementById(
            "monitoringServiceStatus"
        );

    const intervalElement =
        document.getElementById(
            "monitoringServiceInterval"
        );

    const lastPollElement =
        document.getElementById(
            "monitoringServiceLastPoll"
        );

    const nextPollElement =
        document.getElementById(
            "monitoringServiceNextPoll"
        );

    const startButton =
        document.getElementById(
            "startMonitoringButton"
        );

    const stopButton =
        document.getElementById(
            "stopMonitoringButton"
        );


    statusElement.textContent =
        data.running
            ? "RUNNING"
            : "STOPPED";


    intervalElement.textContent =
        formatIntervalSeconds(
            data.interval_seconds
        );


    lastPollElement.textContent =
        data.last_poll
            ? formatDateTime(
                data.last_poll
            )
            : "—";


    nextPollElement.textContent =
        data.next_poll
            ? formatDateTime(
                data.next_poll
            )
            : "—";


    startButton.disabled =
        Boolean(data.running);

    stopButton.disabled =
        !data.running;
}


async function startMonitoring() {

    const select =
        document.getElementById(
            "monitoringIntervalSelect"
        );

    const intervalSeconds =
        Number(
            select.value
        );


    const response =
        await fetch(
            "/api/monitoring/start",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json",
                },

                body: JSON.stringify({
                    interval_seconds:
                        intervalSeconds,

                    profile:
                        "FULL",
                }),
            }
        );


    if (!response.ok) {
        throw new Error(
            `Monitoring start HTTP ${response.status
            }`
        );
    }

    await response.json();

    await loadMonitoringServiceStatus();
    await loadMonitoringStatus();
    await loadMonitoringRuns();
}


async function stopMonitoring() {

    console.log(
        "Stop request sending..."
    );

    const response =
        await fetch(
            "/api/monitoring/stop",
            {
                method: "POST",
            }
        );


    console.log(
        "Stop HTTP status:",
        response.status
    );


    if (!response.ok) {
        throw new Error(
            `Monitoring stop HTTP ${response.status
            }`
        );
    }


    const result =
        await response.json();


    console.log(
        "Stop response:",
        result
    );


    await loadMonitoringServiceStatus();
}

function initializeMonitoringControls() {

    const startButton =
        document.getElementById(
            "startMonitoringButton"
        );

    const stopButton =
        document.getElementById(
            "stopMonitoringButton"
        );


    startButton.addEventListener(
        "click",
        async () => {
            try {
                await startMonitoring();
            } catch (error) {
                console.error(
                    "Monitoring başlatılamadı:",
                    error
                );
            }
        }
    );


    stopButton.addEventListener(
        "click",
        async () => {

            console.log(
                "Stop Monitoring clicked"
            );

            try {

                await stopMonitoring();

            } catch (error) {

                console.error(
                    "Monitoring durdurulamadı:",
                    error
                );
            }
        }
    );
}
let monitoringRefreshTimer = null;


function startMonitoringAutoRefresh() {

    if (monitoringRefreshTimer) {
        clearInterval(
            monitoringRefreshTimer
        );
    }

    monitoringRefreshTimer = setInterval(
        async () => {
            try {
                await Promise.all([
                    loadMonitoringStatus(),
                    loadMonitoringServiceStatus(),
                    loadMonitoringRuns(),
                ]);
            } catch (error) {
                console.error(
                    "Monitoring auto-refresh hatası:",
                    error
                );
            }
        },
        5000
    );
}

initializeMonitoring();