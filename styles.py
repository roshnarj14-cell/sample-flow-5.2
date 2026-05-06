import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

@router.get("/styles", response_class=HTMLResponse)
def styles_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import StyleController, BrandController, MerchantController
    styles = StyleController.get_all()
    brands = BrandController.get_all()
    merchants = MerchantController.get_all()
    return templates.TemplateResponse("styles.html", {
        "request": request, "user": user, "active": "styles",
        "styles": styles, "brands": brands, "merchants": merchants
    })

@router.post("/styles/create")
def styles_create(request: Request,
    style_code: str = Form(""), style_name: str = Form(""),
    brand_id: str = Form(""), merchant_id: str = Form(""),
    season: str = Form(""), garment_category: str = Form(""),
    fabric: str = Form(""), fabric_composition: str = Form(""),
    color: str = Form(""), target_fob: str = Form(""),
    target_dispatch: str = Form(""), design_notes: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import StyleController
    StyleController.create(style_code, style_name,
        int(brand_id) if brand_id else None,
        int(merchant_id) if merchant_id else None,
        season, garment_category, fabric, fabric_composition,
        color, float(target_fob) if target_fob else None,
        target_dispatch, design_notes, user["id"])
    return RedirectResponse("/styles", 302)

@router.post("/styles/update")
def styles_update(request: Request,
    style_id: int = Form(...), style_name: str = Form(""),
    brand_id: str = Form(""), merchant_id: str = Form(""),
    season: str = Form(""), garment_category: str = Form(""),
    fabric: str = Form(""), color: str = Form(""),
    target_dispatch: str = Form(""), status: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("""UPDATE styles SET style_name=?, brand_id=?, merchant_id=?,
        season=?, garment_category=?, fabric=?, color=?, target_dispatch=?,
        status=?, updated_at=datetime('now') WHERE id=?""",
        (style_name, int(brand_id) if brand_id else None,
         int(merchant_id) if merchant_id else None,
         season, garment_category, fabric, color, target_dispatch, status, style_id))
    conn.commit(); conn.close()
    return RedirectResponse("/styles", 302)

@router.post("/styles/delete")
def styles_delete(request: Request, style_id: int = Form(...)):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM styles WHERE id=?", (style_id,))
    conn.commit(); conn.close()
    return RedirectResponse("/styles", 302)
