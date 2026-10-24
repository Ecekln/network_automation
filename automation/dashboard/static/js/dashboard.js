async function fetchJson(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(
            `HTTP ${response.status}`
        );
    }

    return response.json();
}


function formatValue(value) {
    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }

    return value;
}


function createStatusBadge(status) {
    const normalized = (
        status || "UNKNOWN"
    ).toUpperCase();

    const className =
        normalized === "REACHABLE"
            ? "status-reachable"
            : "status-unreachable";

    return `
        <span class="
            status-badge
            ${className}
        ">
            ${normalized}
        </span>
    `;
}


async function loadSummary() {
    const summary = await fetchJson(
        "/api/dashboard/summary"
    );

    document.getElementById(
        "totalDevices"
    ).textContent =
        summary.total_devices;

    document.getElementById(
        "reachableDevices"
    ).textContent =
        summary.reachable;

    document.getElementById(
        "unreachableDevices"
    ).textContent =
        summary.unreachable;

    document.getElementById(
        "activeAlerts"
    ).textContent =
        summary.active_alerts;

    document.getElementById(
        "lastUpdate"
    ).textContent =
        summary.last_update
            ? `Last update: ${summary.last_update}`
            : "Last update: -";
}


async function loadDevices() {
    const response = await fetchJson(
        "/api/devices"
    );

    const tbody = document.getElementById(
        "deviceTableBody"
    );

    tbody.innerHTML = "";

    for (
        const item of response.devices
    ) {
        const device =
            item.device || {};

        const system =
            item.system || {};

        const summary =
            item.interface_summary || {};

        const memory =
            system.memory || {};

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
                ${formatValue(
            device.hostname
        )}
            </td>

            <td>
                ${formatValue(
            device.vendor
        )}
            </td>

            <td>
                ${formatValue(
            device.ip_address
        )}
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
                ${memory.usage_percent ??
            memory.percent ??
            "—"
            }
            </td>

            <td>
                ${summary.total
                ? `${summary.up ?? 0}/${summary.total}`
                : "—"
            }
            </td>
        `;

        tbody.appendChild(
            row
        );
    }
}


async function loadPolicy() {
    const policy = await fetchJson(
        "/api/monitoring/policy"
    );

    const grid = document.getElementById(
        "policyGrid"
    );

    grid.innerHTML = "";

    for (
        const [
            name,
            config
        ] of Object.entries(
            policy.collectors
        )
    ) {
        const card =
            document.createElement("div");

        card.className =
            "policy-card";

        const minutes =
            config.interval_seconds / 60;

        card.innerHTML = `
            <div class="policy-name">
                ${name}
            </div>

            <div class="policy-meta">
                ${config.enabled
                ? "Enabled"
                : "Disabled"
            }
                ·
                ${minutes} min
            </div>
        `;

        grid.appendChild(
            card
        );
    }
}

function applyTheme(theme) {
    document.body.setAttribute(
        "data-theme",
        theme
    );

    localStorage.setItem(
        "dashboardTheme",
        theme
    );

    const themeIcon =
        document.getElementById(
            "themeIcon"
        );

    const themeText =
        document.getElementById(
            "themeText"
        );

    if (theme === "dark") {
        themeIcon.textContent = "☀";
        themeText.textContent =
            "Açık Mod";
    } else {
        themeIcon.textContent = "☾";
        themeText.textContent =
            "Koyu Mod";
    }
}


function initializeTheme() {
    const savedTheme =
        localStorage.getItem(
            "dashboardTheme"
        );

    const theme =
        savedTheme || "dark";

    applyTheme(theme);

    const button =
        document.getElementById(
            "themeToggle"
        );

    button.addEventListener(
        "click",
        () => {
            const currentTheme =
                document.body.getAttribute(
                    "data-theme"
                );

            const nextTheme =
                currentTheme === "dark"
                    ? "light"
                    : "dark";

            applyTheme(
                nextTheme
            );
        }
    );
}

async function initializeDashboard() {
    try {
        await Promise.all([
            loadSummary(),
            loadDevices(),
            loadPolicy(),
        ]);

    } catch (error) {
        console.error(
            "Dashboard yüklenemedi:",
            error
        );
    }
}


initializeDashboard();