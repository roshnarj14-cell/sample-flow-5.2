import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

def calc_wash_otif(records):
    total = [r for r in records if r.get('wash_type') != 'NON-WASH' and r.get('sent_date')]
    on_time = [r for r in total if r.get('received_date') and r.get('result') == 'Pass']
    pct = round(len(on_time) / len(total) * 100, 1) if total else 0
    return {
        'otif_pct': pct, 'on_time': len(on_time), 'total': len(total),
        'pending': len([r for r in total if not r.get('received_date')]),
        'failed': len([r for r in total if r.get('result') == 'Fail']),
        'pass': len([r for r in total if r.get('result') == 'Pass']),
    }

def get_all_wash():
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM wash_reports ORDER BY created_at DESC").fetchall()]
    conn.close()
    return rows

@router.get("/wash", response_class=HTMLResponse)
def wash_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    records = get_all_wash()
    wash_otif = calc_wash_otif(records)
    wash_lead_times = {
        'BASIC': '1 day', 'NON-WASH': 'N/A', 'DENIM CRITICAL': '5 days',
        'RFD/OD': '3 days', 'DENIM NON-CRITICAL': '3 days', 'TBC': 'Variable'
    }
    return templates.TemplateResponse("wash.html", {
        "request": request, "user": user, "active": "wash",
        "records": records, "wash_otif": wash_otif,
        "wash_lead_times": wash_lead_times
    })
@router.post("/wash/create")
def wash_create(request: Request,
    style_code: str = Form(""), customer: str = Form(""),
    merchant: str = Form(""), season: str = Form(""),
    color: str = Form(""), fabric_type: str = Form(""),
    sample_type: str = Form(""), wash_type: str = Form(""),
    wash_unit: str = Form(""), sent_date: str = Form(""),
    received_date: str = Form(""), result: str = Form("Pending"),
    comments: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    conn = get_connection()
    conn.execute("""INSERT INTO wash_reports
        (style_code, customer, merchant, season, color, fabric_type,
         sample_type, wash_type, required_wash, wash_unit, sent_date,
         received_date, result, comments, created_by)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (style_code, customer, merchant, season, color, fabric_type,
         sample_type, wash_type, wash_type, wash_unit,
         sent_date or None, received_date or None,
         result, comments, user["id"]))
    conn.commit(); conn.close()
    return RedirectResponse("/wash", 302)

@router.post("/wash/update/{record_id}")
def wash_update(request: Request, record_id: int,
    received_date: str = Form(""), result: str = Form(""),
    comments: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    conn = get_connection()
    conn.execute("UPDATE wash_reports SET received_date=?, result=?, comments=? WHERE id=?",
        (received_date or None, result, comments, record_id))
    conn.commit(); conn.close()
    return RedirectResponse("/wash", 302)

@router.post("/wash/delete/{record_id}")
def wash_delete(request: Request, record_id: int):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    conn = get_connection()
    conn.execute("DELETE FROM wash_reports WHERE id=?", (record_id,))
    conn.commit(); conn.close()
    return RedirectResponse("/wash", 303)

@router.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    return templates.TemplateResponse("reports.html", {
        "request": request, "user": user, "active": "reports"
    })