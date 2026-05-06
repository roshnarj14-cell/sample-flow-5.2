import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

@router.get("/samples", response_class=HTMLResponse)
def samples_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import SampleController, StyleController
    samples = SampleController.get_all()
    styles = StyleController.get_all()
    return templates.TemplateResponse("samples.html", {
        "request": request, "user": user, "active": "samples",
        "samples": samples, "styles": styles
    })

@router.post("/samples/create")
def samples_create(request: Request,
    style_id: int = Form(...), sample_type: str = Form(""),
    size: str = Form(""), color: str = Form(""),
    due_date: str = Form(""), remarks: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import SampleController
    SampleController.create(style_id, sample_type, size, color, due_date, user["id"])
    return RedirectResponse("/samples", 302)

@router.post("/samples/move")
def samples_move(request: Request,
    sample_db_id: int = Form(...), to_dept: str = Form(...),
    status: str = Form("In Progress"), notes: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import SampleController
    SampleController.move_sample(sample_db_id, to_dept, status, user["id"], notes)
    return RedirectResponse("/samples", 302)

@router.post("/samples/update")
def samples_update(request: Request,
    sample_db_id: int = Form(...), sample_type: str = Form(""),
    size: str = Form(""), color: str = Form(""),
    due_date: str = Form(""), remarks: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("""UPDATE samples SET sample_type=?, size=?, color=?,
        due_date=?, remarks=?, updated_at=datetime('now') WHERE id=?""",
        (sample_type, size, color, due_date, remarks, sample_db_id))
    conn.commit(); conn.close()
    return RedirectResponse("/samples", 302)

@router.post("/samples/delete")
def samples_delete(request: Request, sample_db_id: int = Form(...)):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM sample_movements WHERE sample_id=?", (sample_db_id,))
    conn.execute("DELETE FROM qa_checks WHERE sample_id=?", (sample_db_id,))
    conn.execute("DELETE FROM samples WHERE id=?", (sample_db_id,))
    conn.commit(); conn.close()
    return RedirectResponse("/samples", 302)
