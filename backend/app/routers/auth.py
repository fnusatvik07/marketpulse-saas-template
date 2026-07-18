"""Sign-up — Level 4 helper.

Supabase requires email confirmation by default, so a plain client-side signUp
creates a user who can't log in yet. We instead create the user through the
service-role admin API with email_confirm=true, so they can sign in immediately.
(In a real product you'd send a confirmation email; auto-confirm keeps the class
demo friction-free.)
"""
import requests
from fastapi import APIRouter, HTTPException

from ..config import settings
from ..models import SignupRequest

router = APIRouter(tags=["auth"])


@router.post("/auth/signup", status_code=201)
def signup(body: SignupRequest):
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    res = requests.post(
        f"{settings.supabase_url}/auth/v1/admin/users",
        headers={
            "apikey": settings.supabase_service_role_key,
            "Authorization": f"Bearer {settings.supabase_service_role_key}",
            "Content-Type": "application/json",
        },
        json={"email": body.email, "password": body.password, "email_confirm": True},
        timeout=20,
    )
    if res.status_code >= 400:
        body_json = res.json() if res.content else {}
        detail = body_json.get("msg") or body_json.get("error_description") or "Sign-up failed"
        raise HTTPException(status_code=res.status_code, detail=detail)
    return {"status": "created"}
