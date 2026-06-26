from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from starlette.templating import Jinja2Templates

from app.database.session import get_db
from app.database.models import Outlet, GoogleAccount
from app.services.outlet_service import get_outlet, get_or_create_google_account
from app.services.gbp_service import exchange_code_for_token, build_oauth_url

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/auth/google/{outlet_id}")
async def auth_google(outlet_id: int, db: AsyncSession = Depends(get_db)):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")

    account = outlet.google_account
    if not account:
        account = await get_or_create_google_account(db, outlet.google_account_email)
        outlet.google_account_id = account.id
        await db.commit()

    try:
        oauth_url = build_oauth_url(str(account.id))
    except ValueError as e:
        return HTMLResponse(
            f"<html><body style='font-family:sans-serif;padding:40px'><h2>Configuration Error</h2>"
            f"<p>{e}</p><p>Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env first.</p></body></html>"
        )
    return RedirectResponse(url=oauth_url)


@router.get("/auth/callback")
async def auth_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    db: AsyncSession = Depends(get_db),
):
    if error:
        return HTMLResponse(f"<h2>Auth Error: {error}</h2><p>Please try again.</p>")

    if not code or not state:
        return HTMLResponse("<h2>Missing authorization code.</h2>")

    try:
        account_id = int(state)
    except ValueError:
        return HTMLResponse("<h2>Invalid state parameter.</h2>")

    result = await db.execute(
        select(GoogleAccount).options(selectinload(GoogleAccount.outlets))
        .where(GoogleAccount.id == account_id)
    )
    account = result.scalar_one_or_none()
    if not account:
        return HTMLResponse("<h2>Google account not found.</h2>")

    token_data = await exchange_code_for_token(code)
    if not token_data:
        return HTMLResponse("<h2>Failed to exchange authorization code.</h2>")

    account.set_oauth_token(token_data)
    await db.commit()

    outlets = account.outlets or []
    names = ", ".join(o.name for o in outlets) if outlets else f"Account #{account.id}"

    return HTMLResponse(
        f"""
    <html><body style="font-family:sans-serif;background:#F5F0E8;padding:40px;text-align:center">
      <h2 style="color:#5C4033">✓ Google Account Connected!</h2>
      <p style="color:#666">{len(outlets)} outlet(s) authorized: {names}</p>
      <a href="/"
         style="display:inline-block;margin-top:20px;padding:12px 24px;background:#C9A96E;color:white;text-decoration:none;border-radius:6px">
        Back to Dashboard
      </a>
    </body></html>
    """
    )
