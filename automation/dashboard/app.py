from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from automation.dashboard.routes.dashboard_api import (
    router as dashboard_api_router,
)
from automation.dashboard.routes.devices_api import (
    router as devices_api_router,
)
from automation.dashboard.routes.monitoring_api import (
    router as monitoring_api_router,
)
from automation.dashboard.routes.pages import (
    router as pages_router,
)
from automation.dashboard.routes.device import router as device_router
from automation.dashboard.routes.automation_api import (
    router as automation_api_router,
)
from automation.dashboard.routes.alerts_api import (
    router as alerts_api_router,
)
from automation.dashboard.routes.settings_api import (
    router as settings_api_router,
)

BASE_DIR = Path(
    "automation/dashboard"
)


app = FastAPI(
    title="Network Operations Platform",
    version="1.0.0",
)


app.mount(
    "/static",
    StaticFiles(
        directory=BASE_DIR / "static"
    ),
    name="static",
)


app.include_router(
    pages_router
)

app.include_router(
    dashboard_api_router
)

app.include_router(
    devices_api_router
)

app.include_router(
    monitoring_api_router
)

app.include_router(
    device_router
)
app.include_router(
    automation_api_router
)
app.include_router(
    alerts_api_router
)
app.include_router(
    settings_api_router
)