from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

router = APIRouter()
templates = Jinja2Templates(directory=".")


@router.get("/bom-builder", response_class=HTMLResponse)
def bom_builder(request: Request):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    styles  = conn.execute("SELECT id, style_code, style_name FROM styles ORDER BY style_code").fetchall()
    fabrics = conn.execute("SELECT id, fabric_code, fabric_name FROM fabric_master WHERE active=1 ORDER BY fabric_code").fetchall()
    trims   = conn.execute("SELECT id, trim_code, trim_name FROM trims_master WHERE active=1 ORDER BY trim_code").fetchall()
    conn.close()
    return templates.TemplateResponse("bom_builder.html", {
        "request": request, "user": user,
        "styles": styles, "fabrics": fabrics, "trims": trims,
        "active": "bom-builder"
    })
