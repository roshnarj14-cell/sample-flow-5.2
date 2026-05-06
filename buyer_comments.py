import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=os.path.dirname(os.path.abspath(__file__)))

def get_user(r): return r.session.get("user")

@router.get("/buyer-comments", response_class=HTMLResponse)
def buyer_comments_page(request: Request):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    from guards import require_role
    block = require_role(request, ['Admin', 'Merchandiser', 'Manager'])
    if block: return block
    from database import get_connection
    conn = get_connection()
    # Get all indents with buyer comments joined
    indents = [dict(r) for r in conn.execute("""
        SELECT i.id, i.indent_no, i.style_code, i.style_name, i.season,
               i.sample_type, i.status, i.wip_stage, i.target_dispatch,
               b.name as brand_name
        FROM indents i
        LEFT JOIN brands b ON i.brand_id = b.id
        ORDER BY i.created_at DESC
    """).fetchall()]
    # Get all buyer comments
    comments = [dict(r) for r in conn.execute("""
        SELECT bc.*, u.full_name as logged_by_name
        FROM buyer_comments bc
        LEFT JOIN users u ON bc.logged_by = u.id
        ORDER BY bc.created_at DESC
    """).fetchall()]
    conn.close()
    # Group comments by indent_id
    comments_by_indent = {}
    for c in comments:
        iid = c['indent_id']
        if iid not in comments_by_indent:
            comments_by_indent[iid] = []
        comments_by_indent[iid].append(c)
    return templates.TemplateResponse("buyer_comments.html", {
        "request": request, "user": user, "active": "buyer_comments",
        "indents": indents, "comments_by_indent": comments_by_indent,
        "all_comments": comments
    })

@router.post("/buyer-comments/add")
def add_buyer_comment(
    request: Request,
    indent_id: int = Form(...),
    buyer_feedback: str = Form(""),
    decision: str = Form(...),
    revision_notes: str = Form(""),
    next_action: str = Form("")
):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    if not decision or decision == "-- Select Decision --":
        return RedirectResponse("/buyer-comments?error=decision_required", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("""
        INSERT INTO buyer_comments
        (indent_id, buyer_feedback, decision, revision_notes, next_action, logged_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
    """, (indent_id, buyer_feedback, decision, revision_notes, next_action, user['id']))
    conn.commit()
    conn.close()
    return RedirectResponse("/buyer-comments", 302)

@router.post("/buyer-comments/delete")
def delete_buyer_comment(request: Request, comment_id: int = Form(...)):
    user = get_user(request)
    if not user: return RedirectResponse("/login", 302)
    if user['role'] not in ['Admin', 'Manager']:
        return RedirectResponse("/buyer-comments", 302)
    from database import get_connection
    conn = get_connection()
    conn.execute("DELETE FROM buyer_comments WHERE id=?", (comment_id,))
    conn.commit()
    conn.close()
    return RedirectResponse("/buyer-comments", 302)
