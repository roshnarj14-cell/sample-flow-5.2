import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

@router.get("/indent", response_class=HTMLResponse)
def indent_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from guards import require_role
    block = require_role(request, ['Admin', 'Merchandiser'])
    if block: return block
    from main_controller import IndentController
    from business_logic import calc_indent_delay
    from database import get_connection
    conn = get_connection()
    brands = [dict(r) for r in conn.execute("SELECT id, name FROM brands ORDER BY name").fetchall()]
    merchants = [dict(r) for r in conn.execute("SELECT id, name FROM merchants ORDER BY name").fetchall()]
    fabrics = [dict(r) for r in conn.execute("SELECT fabric_code, fabric_name, composition FROM fabric_master WHERE active=1 ORDER BY fabric_code").fetchall()]
    trims = [dict(r) for r in conn.execute("SELECT trim_code, trim_name FROM trims_master WHERE active=1 ORDER BY trim_code").fetchall()]
    conn.close()
    indents = IndentController.get_all()
    for i in indents:
        i["_delay"] = calc_indent_delay(i)
    return templates.TemplateResponse("indent.html", {
        "request": request, "user": user, "active": "indent",
        "indents": indents, "brands": brands, "merchants": merchants,
        "fabrics": fabrics, "trims": trims
    })

@router.post("/indent/create")
def indent_create(request: Request,
    style_code: str = Form(""), style_name: str = Form(""),
    brand_id: str = Form(""), merchant_id: str = Form(""),
    season: str = Form(""), sample_type: str = Form(""),
    size: str = Form(""), qty: str = Form("1"),
    color: str = Form(""), wash_type: str = Form(""),
    body_fabric_code: str = Form(""), body_fabric_desc: str = Form(""),
    fabric_composition: str = Form(""), fabric_status: str = Form(""),
    trim_fabric_code: list = Form([]), trim_desc: str = Form(""),
    fabric_placement: str = Form(""), special_requirements: str = Form(""),
    print_embroidery: str = Form(""), thread_top_stitch: str = Form(""),
    thread_body: str = Form(""), button_details: str = Form(""),
    erp_ref: str = Form(""), indent_date: str = Form(""),
    target_dispatch: str = Form(""), is_planned: str = Form("0"),
    priority: str = Form("Normal"), remarks: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import IndentController
    from datetime import date
    IndentController.create({
        "style_code": style_code, "style_name": style_name,
        "brand_id": int(brand_id) if brand_id and brand_id.strip() else None,
"merchant_id": int(merchant_id) if merchant_id and merchant_id.strip() else None,
        "season": season, "sample_type": sample_type,
        "size": size, "qty": int(qty) if qty else 1,
        "color": color, "wash_type": wash_type,
        "body_fabric_code": body_fabric_code,
        "body_fabric_desc": body_fabric_desc,
        "fabric_composition": fabric_composition,
        "fabric_status": fabric_status,
        "trim_fabric_code": ", ".join(trim_fabric_code),
        "trim_desc": trim_desc,
        "fabric_placement": fabric_placement,
        "special_requirements": special_requirements,
        "print_embroidery": print_embroidery,
        "thread_top_stitch": thread_top_stitch,
        "thread_body": thread_body,
        "button_details": button_details,
        "erp_ref": erp_ref,
        "indent_date": indent_date or date.today().isoformat(),
        "target_dispatch": target_dispatch or None,
        "is_planned": int(is_planned) if is_planned else 0,
        "priority": priority, "remarks": remarks,
        "created_by": None
    })
    return RedirectResponse("/indent", 302)
@router.post("/indent/update")
def indent_update(request: Request,
    indent_id: int = Form(...), status: str = Form("Pending"),
    is_planned: int = Form(0), remarks: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("""UPDATE indents SET status=?, is_planned=?, remarks=?,
        updated_at=datetime('now') WHERE id=?""",
        (status, is_planned, remarks, indent_id))
    conn.commit(); conn.close()
    return RedirectResponse("/indent", 302)

@router.post("/indent/update-full")
def indent_update_full(request: Request,
    indent_id: int = Form(...), status: str = Form("Pending"),
    wip_stage: str = Form("U/P"), is_planned: int = Form(0),
    priority: str = Form("Normal"), remarks: str = Form(""),
    target_dispatch: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("""UPDATE indents SET status=?, wip_stage=?, is_planned=?,
        priority=?, remarks=?, target_dispatch=?, updated_at=datetime('now')
        WHERE id=?""",
        (status, wip_stage, is_planned, priority, remarks, target_dispatch, indent_id))
    conn.commit(); conn.close()
    return RedirectResponse("/indent", 302)

@router.post("/indent/delete")
def indent_delete(request: Request, indent_id: int = Form(...)):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM indents WHERE id=?", (indent_id,))
    conn.commit(); conn.close()
    return RedirectResponse("/indent", 302)
