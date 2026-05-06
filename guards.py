"""
Route guards - role-based access control for all pages.
Import get_user and check_role in any route file.
"""
from fastapi.responses import RedirectResponse


def get_user(request):
    return request.session.get("user")


def require_role(request, allowed_roles: list):
    user = get_user(request)
    if not user:
        return RedirectResponse("/login", 302)
    if user["role"] not in allowed_roles:
        return RedirectResponse("/dashboard", 302)
    return None  # means access granted
