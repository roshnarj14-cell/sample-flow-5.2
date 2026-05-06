import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

@router.get("/dispatch", response_class=HTMLResponse)
def dispatch_page(request: Request, tab: str = "history"):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import DispatchController, SampleController
    dispatches = DispatchController.get_all()
    samples = SampleController.get_all()
    ready = [s for s in samples if s.get("current_status") in ["Approved", "In Progress", "QA Hold"]]
    return templates.TemplateResponse("dispatch.html", {
        "request": request, "user": user, "active": "dispatch",
        "dispatches": dispatches, "pending": ready, "tab": tab
    })

@router.post("/dispatch/submit")
def dispatch_submit(request: Request,
    sample_db_id: int = Form(...),
    recipient: str = Form(""), address: str = Form(""),
    courier: str = Form(""), tracking_no: str = Form(""),
    dispatch_date: str = Form(""), notes: str = Form("")):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from main_controller import DispatchController
    DispatchController.dispatch_sample(
        sample_db_id, recipient, address, courier,
        tracking_no, dispatch_date, user["id"], notes)
    return RedirectResponse("/dispatch", 302)

@router.post("/dispatch/delete")
def dispatch_delete(request: Request, dispatch_id: int = Form(...)):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM dispatches WHERE id=?", (dispatch_id,))
    conn.commit(); conn.close()
    return RedirectResponse("/dispatch", 302)
