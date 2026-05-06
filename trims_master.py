from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

router = APIRouter()
templates = Jinja2Templates(directory=".")


@router.get("/trims-master", response_class=HTMLResponse)
def trims_master(request: Request):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    trims = conn.execute("SELECT * FROM trims_master WHERE active=1 ORDER BY trim_type, trim_code").fetchall()
    conn.close()
    return templates.TemplateResponse("trims_master.html", {
        "request": request, "user": user, "trims": trims, "active": "trims-master"
    })


@router.post("/trims-master/add")
def trims_master_add(
    request: Request,
    trim_code: str = Form(...),
    trim_name: str = Form(...),
    trim_type: str = Form(None),
    size_spec: str = Form(None),
    supplier: str = Form(None),
    cost_per_unit: float = Form(None),
    uom: str = Form("PCS"),
    notes: str = Form(None),
):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO trims_master (trim_code, trim_name, trim_type, size_spec,
                supplier, cost_per_unit, uom, notes)
            VALUES (?,?,?,?,?,?,?,?)
        """, (trim_code, trim_name, trim_type, size_spec, supplier, cost_per_unit, uom, notes))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
    return RedirectResponse("/trims-master", status_code=303)


# ─── BULK API ─────────────────────────────────────────────────────────────────

from fastapi import Body
from fastapi.responses import JSONResponse
from typing import List, Optional
from pydantic import BaseModel

class TrimIn(BaseModel):
    trim_code: Optional[str] = None
    trim_name: str
    trim_type: Optional[str] = None
    size_spec: Optional[str] = None
    supplier: Optional[str] = None
    cost_per_unit: Optional[float] = None
    uom: Optional[str] = "PCS"
    notes: Optional[str] = None

@router.post("/api/trims")
def api_bulk_insert_trims(trims: List[TrimIn]):
    conn = get_connection()
    inserted, skipped = 0, 0
    for t in trims:
        existing = conn.execute(
            "SELECT id FROM trims_master WHERE trim_name = ?", (t.trim_name,)
        ).fetchone()
        if existing:
            skipped += 1
            continue
        if not t.trim_code:
            count = conn.execute("SELECT COUNT(*) FROM trims_master").fetchone()[0]
            t.trim_code = f"TRM{str(count+1).zfill(3)}"
        try:
            conn.execute("""
                INSERT INTO trims_master
                    (trim_code, trim_name, trim_type, size_spec,
                     supplier, cost_per_unit, uom, notes)
                VALUES (?,?,?,?,?,?,?,?)
            """, (t.trim_code, t.trim_name, t.trim_type, t.size_spec,
                  t.supplier, t.cost_per_unit, t.uom, t.notes))
            inserted += 1
        except Exception as e:
            skipped += 1
    conn.commit()
    conn.close()
    return JSONResponse({"status": "ok", "inserted": inserted, "skipped": skipped})
