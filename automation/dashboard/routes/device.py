from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["device"])

BASE_DIR = Path("automation/dashboard")

templates = Jinja2Templates(directory=BASE_DIR / "templates")


@router.get("/device/{hostname}", response_class=HTMLResponse)
def device_detail(request: Request, hostname: str):

    return templates.TemplateResponse(
        "device_detail.html",
        {
            "request": request,
            "hostname": hostname,
            "active_page": "devices",
        },
    )