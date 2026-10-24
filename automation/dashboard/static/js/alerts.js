let alertHistoryData = [];

function formatAlertDate(value) {
    if (!value) {
        return "—";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "—";
    }

    return date.toLocaleString("tr-TR", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit"
    });
}


function alertValue(value) {
    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }

    return value;
}


function createAlertBadge(value, type) {
    const normalized =
        String(value || "UNKNOWN").toUpperCase();

    let className = "";

    if (type === "severity") {
        if (normalized === "CRITICAL") {
            className = "alert-badge-critical";
        } else if (normalized === "WARNING") {
            className = "alert-badge-warning";
        } else {
            className = "alert-badge-info";
        }
    }

    if (type === "status") {

        if (normalized === "RESOLVED") {

            className =
                "alert-badge-resolved";

        } else if (normalized === "EVENT") {

            className =
                "alert-badge-event";

        } else {

            className =
                "alert-badge-open";
        }
    }

    return `
        <span class="alert-badge ${className}">
            ${normalized}
        </span>
    `;
}


function renderActiveAlerts(alerts) {

    const tbody =
        document.getElementById(
            "activeAlertsTable"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    if (!alerts.length) {

        tbody.innerHTML = `
            <tr>
                <td colspan="11"
                    style="
                        text-align:center;
                        padding:32px;
                        opacity:0.7;
                    "
                >
                    No active alerts.
                </td>
            </tr>
        `;

        return;
    }

    for (const alert of alerts) {

        const row =
            document.createElement("tr");

        row.innerHTML = `

            <td>
                ${createAlertBadge(
            alert.severity,
            "severity"
        )}
            </td>

            <td>
                <strong>
                    ${alert.hostname ?? "—"}
                </strong>
            </td>

            <td>
                ${alert.ip_address ?? "—"}
            </td>

            <td>
                ${alert.interface ?? "—"}
            </td>

            <td>
                ${alert.type ?? "—"}
            </td>

            <td>
                ${alert.message ?? "—"}
            </td>

            <td>
                ${alertValue(
            alert.current_value
        )}
            </td>

            <td>
                ${alertValue(
            alert.previous_value ??
            alert.threshold
        )}
            </td>

            <td>
                ${formatAlertDate(
            alert.opened_at
        )}
            </td>

            <td>
                ${formatAlertDate(
            alert.updated_at
        )}
            </td>
            <td
                class="alert-duration"
                data-opened-at="${alert.opened_at ?? ""}"
            >
                ${formatAlertDuration(
            alert.opened_at
        )}
            </td>

        `;

        tbody.appendChild(row);
    }
}


function renderAlertHistory(alerts) {

    const tbody =
        document.getElementById(
            "alertHistoryTable"
        );

    if (!tbody) {
        return;
    }

    tbody.innerHTML = "";

    if (!alerts.length) {

        tbody.innerHTML = `
            <tr>
                <td colspan="10"
                    style="
                        text-align:center;
                        padding:32px;
                        opacity:0.7;
                    "
                >
                    No alert history.
                </td>
            </tr>
        `;

        return;
    }

    for (const alert of alerts) {

        const status =
            String(
                alert.status || ""
            ).toUpperCase();

        const eventTime =
            alert.timestamp ??
            alert.opened_at ??
            alert.updated_at ??
            null;

        const openedTime =
            status === "EVENT"
                ? eventTime
                : alert.opened_at;

        const resolvedTime =
            status === "EVENT"
                ? null
                : alert.resolved_at;

        const row =
            document.createElement("tr");

        row.innerHTML = `

            <td>
                ${createAlertBadge(
            alert.status,
            "status"
        )}
            </td>

            <td>
                ${createAlertBadge(
            alert.severity,
            "severity"
        )}
            </td>

            <td>
                <strong>
                    ${alert.hostname ?? "—"}
                </strong>
            </td>

            <td>
                ${alert.interface ?? "—"}
            </td>

            <td>
                ${alert.message ?? "—"}
            </td>

            <td>
                ${alertValue(
            alert.current_value
        )}
            </td>

            <td>
                ${alertValue(
            alert.previous_value ??
            alert.threshold
        )}
            </td>

            <td>
                ${formatAlertDate(
            openedTime
        )}
            </td>

            <td>
                ${formatAlertDate(
            resolvedTime
        )}
            </td>

            <td>
                ${status === "EVENT"
                ? "—"
                : (alert.occurrence_count ?? 1)
            }
            </td>
        `;

        tbody.appendChild(row);
    }
}

function filterAlertHistory() {

    const timeFilter =
        document.getElementById(
            "alertTimeFilter"
        )?.value || "24h";

    const severityFilter =
        document.getElementById(
            "alertSeverityFilter"
        )?.value || "ALL";

    const statusFilter =
        document.getElementById(
            "alertStatusFilter"
        )?.value || "ALL";


    const now = new Date();


    const filtered =
        alertHistoryData.filter(
            alert => {

                /*
                    TIME FILTER
                */

                if (
                    timeFilter !== "all"
                ) {

                    const alertTime =
                        alert.timestamp ??
                        alert.opened_at ??
                        alert.updated_at;

                    const opened =
                        new Date(
                            alertTime
                        );

                    if (
                        !Number.isNaN(
                            opened.getTime()
                        )
                    ) {

                        const difference =
                            now - opened;

                        const hours =
                            difference /
                            (1000 * 60 * 60);


                        if (
                            timeFilter === "24h" &&
                            hours > 24
                        ) {
                            return false;
                        }


                        if (
                            timeFilter === "7d" &&
                            hours > 168
                        ) {
                            return false;
                        }
                    }
                }


                /*
                    SEVERITY FILTER
                */

                if (
                    severityFilter !== "ALL" &&
                    String(
                        alert.severity
                    ).toUpperCase() !==
                    severityFilter
                ) {
                    return false;
                }


                /*
                    STATUS FILTER
                */

                if (
                    statusFilter !== "ALL" &&
                    String(
                        alert.status
                    ).toUpperCase() !==
                    statusFilter
                ) {
                    return false;
                }


                return true;
            }
        );


    renderAlertHistory(
        filtered
    );
}


async function loadActiveAlerts() {

    const response =
        await fetch(
            "/api/alerts/active"
        );

    if (!response.ok) {
        throw new Error(
            `Active alerts HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    document.getElementById(
        "alertsTotal"
    ).textContent =
        data.total ?? 0;

    document.getElementById(
        "alertsCritical"
    ).textContent =
        data.critical ?? 0;


    /*
        API şu anda warning değerini
        ayrıca döndürmüyorsa alerts listesinden
        hesaplıyoruz.
    */

    const alerts =
        data.alerts || [];

    const warningCount =
        alerts.filter(
            alert =>
                String(
                    alert.severity
                ).toUpperCase() ===
                "WARNING"
        ).length;

    document.getElementById(
        "alertsWarning"
    ).textContent =
        warningCount;

    renderActiveAlerts(
        alerts
    );
}


async function loadAlertHistory() {

    const response =
        await fetch(
            "/api/alerts/history?limit=100"
        );

    if (!response.ok) {
        throw new Error(
            `Alert history HTTP ${response.status}`
        );
    }

    const data =
        await response.json();

    const severityCounts =
        countAlertsBySeverity(
            activeAlerts,
            historyAlerts
        );

    document.getElementById(
        "alertsResolved"
    ).textContent =
        severityCounts.resolved;

    alertHistoryData =
        data.alerts || [];

    filterAlertHistory();
}


async function initializeAlerts() {

    try {

        const [
            activeResponse,
            historyResponse
        ] = await Promise.all([
            fetch(
                "/api/alerts/active"
            ),
            fetch(
                "/api/alerts/history?limit=100"
            ),
        ]);

        if (
            !activeResponse.ok ||
            !historyResponse.ok
        ) {
            throw new Error(
                "Alerts API error"
            );
        }

        const activeData =
            await activeResponse.json();

        const historyData =
            await historyResponse.json();

        const activeAlerts =
            activeData.alerts || [];

        const historyAlerts =
            historyData.alerts || [];


        document.getElementById(
            "alertsTotal"
        ).textContent =
            activeData.total ?? 0;

        document.getElementById(
            "alertsCritical"
        ).textContent =
            activeData.critical ?? 0;

        document.getElementById(
            "alertsWarning"
        ).textContent =
            activeData.warning ?? 0;

        document.getElementById(
            "alertsResolved"
        ).textContent =
            historyData.resolved ?? 0;


        renderActiveAlerts(
            activeAlerts
        );

        renderAlertHistory(
            historyAlerts
        );

        renderSeverityChart(
            activeAlerts,
            historyAlerts
        );

        renderAlertsByType(
            historyAlerts
        );

        renderTopAlertDevices(
            historyAlerts
        );

        renderAlertDonut(
            activeData.total ?? 0,
            activeData.critical ?? 0,
            activeData.warning ?? 0,
            severityCounts.resolved
        );

    } catch (error) {

        console.error(
            "Alerts sayfası yüklenemedi:",
            error
        );
    }
}

function countAlertsBySeverity(
    activeAlerts,
    historyAlerts
) {
    const critical =
        activeAlerts.filter(
            alert =>
                String(
                    alert.severity || ""
                ).toUpperCase()
                === "CRITICAL"
        ).length;

    const warning =
        activeAlerts.filter(
            alert =>
                String(
                    alert.severity || ""
                ).toUpperCase()
                === "WARNING"
        ).length;

    const resolved =
        historyAlerts.filter(
            alert => {

                const status =
                    String(
                        alert.status || ""
                    ).toUpperCase();

                const type =
                    String(
                        alert.type || ""
                    ).toUpperCase();

                return (
                    status === "RESOLVED"
                    &&
                    type !== "INTERFACE_DOWN"
                );
            }
        ).length;

    return {
        critical,
        warning,
        resolved,
    };
}


function renderSeverityChart(
    activeAlerts,
    historyAlerts
) {
    const container =
        document.getElementById(
            "alertsSeverityChart"
        );

    if (!container) {
        return;
    }

    const counts =
        countAlertsBySeverity(
            activeAlerts,
            historyAlerts
        );

    const maxValue =
        Math.max(
            counts.critical,
            counts.warning,
            counts.resolved,
            1
        );

    const items = [
        {
            label: "Critical",
            value: counts.critical,
            className:
                "alerts-bar-critical",
        },
        {
            label: "Warning",
            value: counts.warning,
            className:
                "alerts-bar-warning",
        },
        {
            label: "Resolved",
            value: counts.resolved,
            className:
                "alerts-bar-resolved",
        },
    ];

    container.innerHTML = "";

    for (const item of items) {

        const height =
            Math.max(
                4,
                (
                    item.value /
                    maxValue
                ) * 100
            );

        const element =
            document.createElement(
                "div"
            );

        element.className =
            "alerts-bar-item";

        element.innerHTML = `
            <div class="alerts-bar-value">
                ${item.value}
            </div>

            <div class="alerts-bar-track">
                <div
                    class="
                        alerts-bar-fill
                        ${item.className}
                    "
                    style="
                        height:${height}%;
                    "
                ></div>
            </div>

            <span>${item.label}</span>
        `;

        container.appendChild(
            element
        );
    }
}


function renderAlertsByType(
    alerts
) {
    const container =
        document.getElementById(
            "alertsTypeChart"
        );

    if (!container) {
        return;
    }

    const counts = {};

    for (const alert of alerts) {

        const type =
            String(
                alert.type || "UNKNOWN"
            ).toUpperCase();

        if (type === "INTERFACE_DOWN") {
            continue;
        }

        counts[type] =
            (counts[type] || 0) + 1;
    }

    const entries =
        Object.entries(counts)
            .sort(
                (a, b) =>
                    b[1] - a[1]
            );

    const maxValue =
        Math.max(
            ...entries.map(
                entry => entry[1]
            ),
            1
        );

    container.innerHTML = "";

    for (const [type, count] of entries) {

        const percentage =
            (count / maxValue) * 100;

        const row =
            document.createElement(
                "div"
            );

        row.className =
            "alerts-type-row";

        row.innerHTML = `
            <span>
                ${type}
            </span>

            <div
                class="alerts-type-track"
            >
                <div
                    class="alerts-type-fill"
                    style="
                        width:${percentage}%;
                    "
                ></div>
            </div>

            <strong>
                ${count}
            </strong>
        `;

        container.appendChild(
            row
        );
    }

    if (!entries.length) {
        container.innerHTML =
            `<div class="alert-empty-state">
                No alert types.
            </div>`;
    }
}


function renderTopAlertDevices(
    alerts
) {
    const container =
        document.getElementById(
            "alertsTopDevices"
        );

    if (!container) {
        return;
    }

    const counts = {};

    for (const alert of alerts) {

        const type =
            String(
                alert.type || ""
            ).toUpperCase();

        if (type === "INTERFACE_DOWN") {
            continue;
        }

        const hostname =
            alert.hostname ||
            "UNKNOWN";

        counts[hostname] =
            (counts[hostname] || 0) + 1;
    }

    const sorted =
        Object.entries(counts)
            .sort(
                (a, b) =>
                    b[1] - a[1]
            )
            .slice(0, 6);

    container.innerHTML = "";

    for (
        const [hostname, count]
        of sorted
    ) {

        const row =
            document.createElement(
                "div"
            );

        row.className =
            "alerts-top-device-row";

        row.innerHTML = `
            <span>
                ${hostname}
            </span>

            <strong>
                ${count}
            </strong>
        `;

        container.appendChild(
            row
        );
    }

    if (!sorted.length) {
        container.innerHTML =
            `<div class="alert-empty-state">
                No alert devices.
            </div>`;
    }
}


function renderAlertDonut(
    active,
    critical,
    warning,
    resolved
) {
    const donut =
        document.getElementById(
            "alertsDonut"
        );

    if (!donut) {
        return;
    }

    const total =
        critical +
        warning +
        resolved;

    if (total <= 0) {
        donut.style.background =
            "conic-gradient(#22c55e 0deg 360deg)";

        return;
    }

    const criticalDegrees =
        (critical / total) * 360;

    const warningDegrees =
        (warning / total) * 360;

    donut.style.background = `
        conic-gradient(
            #ef4444
            0deg
            ${criticalDegrees}deg,

            #f59e0b
            ${criticalDegrees}deg
            ${criticalDegrees +
        warningDegrees
        }deg,

            #22c55e
            ${criticalDegrees +
        warningDegrees
        }deg
            360deg
        )
    `;
}


function formatAlertDuration(
    openedAt
) {
    if (!openedAt) {
        return "—";
    }

    const opened =
        new Date(openedAt);

    const now =
        new Date();

    if (
        Number.isNaN(
            opened.getTime()
        )
    ) {
        return "—";
    }

    let seconds =
        Math.max(
            0,
            Math.floor(
                (
                    now -
                    opened
                ) / 1000
            )
        );

    const days =
        Math.floor(
            seconds / 86400
        );

    seconds %= 86400;

    const hours =
        Math.floor(
            seconds / 3600
        );

    seconds %= 3600;

    const minutes =
        Math.floor(
            seconds / 60
        );

    if (days > 0) {
        return `${days}d ${hours}h`;
    }

    if (hours > 0) {
        return `${hours}h ${minutes}m`;
    }

    return `${minutes}m`;
}

function initializeAlertFilters() {

    const timeFilter =
        document.getElementById(
            "alertTimeFilter"
        );

    const severityFilter =
        document.getElementById(
            "alertSeverityFilter"
        );

    const statusFilter =
        document.getElementById(
            "alertStatusFilter"
        );

    const resetButton =
        document.getElementById(
            "alertFilterReset"
        );


    timeFilter?.addEventListener(
        "change",
        filterAlertHistory
    );


    severityFilter?.addEventListener(
        "change",
        filterAlertHistory
    );


    statusFilter?.addEventListener(
        "change",
        filterAlertHistory
    );


    resetButton?.addEventListener(
        "click",
        () => {

            if (timeFilter) {
                timeFilter.value =
                    "24h";
            }

            if (severityFilter) {
                severityFilter.value =
                    "ALL";
            }

            if (statusFilter) {
                statusFilter.value =
                    "ALL";
            }

            filterAlertHistory();
        }
    );
}

function updateActiveAlertDurations() {

    const elements =
        document.querySelectorAll(
            ".alert-duration"
        );

    for (const element of elements) {

        const openedAt =
            element.dataset.openedAt;

        element.textContent =
            formatAlertDuration(
                openedAt
            );
    }
}


initializeAlertFilters();

initializeAlerts();

setInterval(
    async () => {
        try {
            await initializeAlerts();
        } catch (error) {
            console.error(
                "Alerts auto-refresh error:",
                error
            );
        }
    },
    5000
);

setInterval(
    updateActiveAlertDurations,
    1000
);