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
        document.getElementById("themeIcon");

    const themeText =
        document.getElementById("themeText");

    if (!themeIcon || !themeText) {
        return;
    }

    if (theme === "dark") {
        themeIcon.textContent = "☀";
        themeText.textContent = "Açık Mod";
    } else {
        themeIcon.textContent = "☾";
        themeText.textContent = "Koyu Mod";
    }
}


function initializeTheme() {
    const savedTheme =
        localStorage.getItem(
            "dashboardTheme"
        );

    applyTheme(
        savedTheme || "dark"
    );

    const button =
        document.getElementById(
            "themeToggle"
        );

    if (!button) {
        return;
    }

    button.addEventListener(
        "click",
        () => {
            const currentTheme =
                document.body.getAttribute(
                    "data-theme"
                );

            applyTheme(
                currentTheme === "dark"
                    ? "light"
                    : "dark"
            );
        }
    );
}


initializeTheme();
