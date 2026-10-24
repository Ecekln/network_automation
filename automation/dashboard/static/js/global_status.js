async function loadGlobalMonitoringStatus() {

    const textElement =
        document.getElementById(
            "globalMonitoringStatusText"
        );

    const dotElement =
        document.getElementById(
            "globalMonitoringStatusDot"
        );

    if (
        !textElement ||
        !dotElement
    ) {
        return;
    }

    try {

        const response =
            await fetch(
                "/api/monitoring/service-status"
            );

        if (!response.ok) {
            throw new Error(
                `Monitoring status HTTP ${response.status
                }`
            );
        }

        const data =
            await response.json();

        if (data.running) {

            textElement.textContent =
                "Monitoring Active";

            dotElement.classList.remove(
                "status-dot-stopped"
            );

            dotElement.classList.add(
                "status-dot-active"
            );

        } else {

            textElement.textContent =
                "Monitoring Stopped";

            dotElement.classList.remove(
                "status-dot-active"
            );

            dotElement.classList.add(
                "status-dot-stopped"
            );
        }

    } catch (error) {

        console.error(
            "Global monitoring status error:",
            error
        );

        textElement.textContent =
            "Monitoring Unknown";

        dotElement.classList.remove(
            "status-dot-active"
        );

        dotElement.classList.add(
            "status-dot-stopped"
        );
    }
}


loadGlobalMonitoringStatus();


setInterval(
    loadGlobalMonitoringStatus,
    5000
);