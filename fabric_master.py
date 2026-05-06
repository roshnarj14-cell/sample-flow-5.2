from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

router = APIRouter()
templates = Jinja2Templates(directory=".")


@router.get("/fabric-master", response_class=HTMLResponse)
def fabric_master(request: Request):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    fabrics = conn.execute("SELECT * FROM fabric_master WHERE active=1 ORDER BY fabric_code").fetchall()
    conn.close()
    return templates.TemplateResponse("fabric_master.html", {
        "request": request, "user": user, "fabrics": fabrics, "active": "fabric-master"
    })


@router.post("/fabric-master/add")
def fabric_master_add(
    request: Request,
    fabric_code: str = Form(...),
    fabric_name: str = Form(...),
    composition: str = Form(None),
    gsm: float = Form(None),
    width_cm: float = Form(None),
    supplier: str = Form(None),
    cost_per_mtr: float = Form(None),
    weave_type: str = Form(None),
    certifications: str = Form(None),
    notes: str = Form(None),
):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO fabric_master (fabric_code, fabric_name, composition, gsm, width_cm,
                supplier, cost_per_mtr, weave_type, certifications, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (fabric_code, fabric_name, composition, gsm, width_cm,
              supplier, cost_per_mtr, weave_type, certifications, notes))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
    return RedirectResponse("/fabric-master", status_code=303)


# ─── BULK API ─────────────────────────────────────────────────────────────────

from fastapi import Body
from fastapi.responses import JSONResponse
from typing import List, Optional
from pydantic import BaseModel

class FabricIn(BaseModel):
    fabric_code: Optional[str] = None
    fabric_name: str
    composition: Optional[str] = None
    gsm: Optional[float] = None
    width_cm: Optional[float] = None
    supplier: Optional[str] = None
    cost_per_mtr: Optional[float] = None
    weave_type: Optional[str] = None
    certifications: Optional[str] = None
    notes: Optional[str] = None

@router.post("/api/fabrics")
def api_bulk_insert_fabrics(fabrics: List[FabricIn]):
    conn = get_connection()
    inserted, skipped = 0, 0
    for f in fabrics:
        existing = conn.execute(
            "SELECT id FROM fabric_master WHERE fabric_name = ?", (f.fabric_name,)
        ).fetchone()
        if existing:
            skipped += 1
            continue
        # Auto-generate fabric_code if not provided
        if not f.fabric_code:
            count = conn.execute("SELECT COUNT(*) FROM fabric_master").fetchone()[0]
            f.fabric_code = f"FAB{str(count+1).zfill(3)}"
        try:
            conn.execute("""
                INSERT INTO fabric_master
                    (fabric_code, fabric_name, composition, gsm, width_cm,
                     supplier, cost_per_mtr, weave_type, certifications, notes)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (f.fabric_code, f.fabric_name, f.composition, f.gsm, f.width_cm,
                  f.supplier, f.cost_per_mtr, f.weave_type, f.certifications, f.notes))
            inserted += 1
        except Exception as e:
            skipped += 1
    conn.commit()
    conn.close()
    return JSONResponse({"status": "ok", "inserted": inserted, "skipped": skipped})
