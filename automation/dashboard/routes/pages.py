from pathlib import Path

from fastapi import (
    APIRouter,
    Request,
)
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


router = APIRouter(
    tags=["pages"],
)


BASE_DIR = Path(
    "automation/dashboard"
)


templates = Jinja2Templates(
    directory=BASE_DIR / "templates"
)


@router.get(
    "/",
    response_class=HTMLResponse,
)
def dashboard_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "active_page": "overview",
        },
    )

@router.get(
    "/devices",
    response_class=HTMLResponse,
)
def devices_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="devices.html",
        context={
            "active_page": "devices",
        },
    )

@router.get(
    "/devices/{hostname}",
    response_class=HTMLResponse,
)
def device_detail_page(
    request: Request,
    hostname: str,
):
    return templates.TemplateResponse(
        request=request,
        name="device_detail.html",
        context={
            "active_page": "devices",
            "hostname": hostname,
        },
    )

@router.get(
    "/monitoring",
    response_class=HTMLResponse,
)
def monitoring_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="monitoring.html",
        context={
            "active_page": "monitoring",
        },
    )
@router.get(
    "/alerts",
    response_class=HTMLResponse,
)
def alerts_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="alerts.html",
        context={
            "active_page": "alerts",
        },
    )

@router.get(
    "/settings",
    response_class=HTMLResponse,
)
def settings_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "active_page": "settings",
        },
    )

@router.get(
    "/automation",
    response_class=HTMLResponse,
)
def automation_page(
    request: Request,
):
    return templates.TemplateResponse(
        request=request,
        name="automation.html",
        context={
            "active_page": "automation",
        },
    )