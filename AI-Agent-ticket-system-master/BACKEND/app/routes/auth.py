import os

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from workos import WorkOSClient

load_dotenv()

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

workos = WorkOSClient(
    api_key=os.getenv("WORKOS_API_KEY"),
    client_id=os.getenv("WORKOS_CLIENT_ID"),
)


# -----------------------------
# Login
# -----------------------------
@router.get("/login")
def login():

    authorization_url = workos.user_management.get_authorization_url(
        provider="authkit",
        redirect_uri=os.getenv("WORKOS_REDIRECT_URI"),
    )

    return RedirectResponse(url=authorization_url)


# -----------------------------
# Callback
# -----------------------------
@router.get("/callback")
def callback(request: Request, code: str):

    try:

        auth = workos.user_management.authenticate_with_code(
            code=code,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        print("Access Token:", auth.access_token)

        response = RedirectResponse(
            url=os.getenv("FRONTEND_URL", "http://127.0.0.1:8000"),
            status_code=302,
        )

        response.set_cookie(
            key="workos_access_token",
            value=auth.access_token,
            httponly=True,
            secure=False,
            samesite="lax",
            path="/",
            max_age=86400,
     )

        return response

    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail=f"Authentication failed : {str(e)}",
        )


# -----------------------------
# Current User
# -----------------------------
@router.get("/me")
def me(request: Request):
    print("Cookies:", request.cookies)

    token = request.cookies.get("workos_access_token")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="User not logged in",
        )

    return {
        "logged_in": True,
        "access_token": token,
    }


# -----------------------------
# Logout
# -----------------------------
@router.get("/logout")
def logout():

    response = RedirectResponse(
        url=os.getenv("FRONTEND_URL", "http://127.0.0.1:8000")
    )

    response.delete_cookie(
        key="workos_access_token",
        path="/",
    )

    return response