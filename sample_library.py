import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

@router.get("/sample-library", response_class=HTMLResponse)
def sample_library(request: Request):
    user = request.session.get("user")
    if not user:
        return RedirectResponse("/login", 302)
    conn = get_connection()
    # Auto-sync styles into sample_library
    styles = conn.execute("SELECT * FROM styles").fetchall()
    for s in styles:
        exists = conn.execute("SELECT id FROM sample_library WHERE style_code=?", (s["style_code"],)).fetchone()
        if not exists:
            conn.execute("""INSERT INTO sample_library (style_code, style_name, category, season, status, created_by)
                VALUES (?,?,?,?,?,?)""",
                (s["style_code"], s["style_name"], s["garment_category"], s["season"], s["status"] or "Active", None))
    conn.commit()
    # Fetch with brand info
    items = conn.execute("""
        SELECT sl.*, b.name as brand_name, st.fabric as fabric_raw,
               st.color, st.target_fob, st.fabric_composition,
               fm.fabric_name, fm.composition
        FROM sample_library sl
        LEFT JOIN styles st ON sl.style_code = st.style_code
        LEFT JOIN brands b ON st.brand_id = b.id
        LEFT JOIN fabric_master fm ON sl.fabric_id = fm.id
        ORDER BY sl.created_at DESC
    """).fetchall()
    fabrics = conn.execute("SELECT id, fabric_code, fabric_name FROM fabric_master WHERE active=1").fetchall()
    conn.close()
    items = [dict(i) for i in items]
    return templates.TemplateResponse("sample_library.html", {
        "request": request, "user": user, "items": items,
        "fabrics": fabrics, "active": "sample-library",
        "total": len(items)
    })

@router.post("/sample-library/add")
def sample_library_add(request: Request,
    style_code: str = Form(...), style_name: str = Form(...),
    category: str = Form(None), fabric_id: int = Form(None),
    season: str = Form(None), status: str = Form("Active"),
    notes: str = Form(None)):
    user = request.session.get("user")
    if not user: return RedirectResponse("/login", 302)
    conn = get_connection()
    try:
        exists = conn.execute("SELECT id FROM sample_library WHERE style_code=?", (style_code,)).fetchone()
        if exists:
            conn.execute("""UPDATE sample_library SET style_name=?, category=?, fabric_id=?,
                season=?, status=?, notes=? WHERE style_code=?""",
                (style_name, category, fabric_id, season, status, notes, style_code))
        else:
            conn.execute("""INSERT INTO sample_library (style_code, style_name, category, fabric_id,
                season, status, notes, created_by) VALUES (?,?,?,?,?,?,?,?)""",
                (style_code, style_name, category, fabric_id, season, status, notes, user.get("id")))
        conn.commit()
    except Exception as e:
        print(f"Sample library error: {e}")
    finally:
        conn.close()
    return RedirectResponse("/sample-library", status_code=303)
