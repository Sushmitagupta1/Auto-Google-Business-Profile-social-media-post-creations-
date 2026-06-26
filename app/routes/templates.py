from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from app.database.session import get_db
from app.database.models import Template
from app.schemas.schemas import TemplateCreate, TemplateUpdate
from app.services.outlet_service import get_outlet
from app.services.template_service import TEMPLATE_OPTIONS

router = APIRouter(tags=["templates"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/outlets/{outlet_id}/templates")
async def list_templates(
    request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)
):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    return templates.TemplateResponse(
        request, "templates.html",
        {"outlet": outlet, "templates": outlet.templates},
    )


@router.get("/outlets/{outlet_id}/templates/new")
async def new_template_form(request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    return templates.TemplateResponse(
        request, "template_form.html",
        {
            "outlet": outlet,
            "template": None,
            "presets": TEMPLATE_OPTIONS,
        },
    )


@router.post("/outlets/{outlet_id}/templates/new")
async def create_template_form(
    request: Request,
    outlet_id: int,
    name: str = Form(...),
    body_template: str = Form(...),
    cta_type: str = Form("LEARN_MORE"),
    cta_url: str = Form(""),
    topic_type: str = Form("STANDARD"),
    db: AsyncSession = Depends(get_db),
):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    template = Template(
        outlet_id=outlet_id,
        name=name,
        body_template=body_template,
        cta_type=cta_type,
        cta_url=cta_url or None,
        topic_type=topic_type,
    )
    db.add(template)
    await db.commit()
    return RedirectResponse(url=f"/outlets/{outlet_id}/templates", status_code=303)


@router.get("/templates/{template_id}/edit")
async def edit_template_form(
    request: Request, template_id: int, db: AsyncSession = Depends(get_db)
):
    result = await db.get(Template, template_id)
    if not result:
        raise HTTPException(404, "Template not found")
    return templates.TemplateResponse(
        request, "template_form.html",
        {
            "outlet": result.outlet,
            "template": result,
            "presets": TEMPLATE_OPTIONS,
        },
    )


@router.post("/templates/{template_id}/edit")
async def update_template_form(
    request: Request,
    template_id: int,
    name: str = Form(...),
    body_template: str = Form(...),
    cta_type: str = Form("LEARN_MORE"),
    cta_url: str = Form(""),
    topic_type: str = Form("STANDARD"),
    is_active: bool = Form(True),
    db: AsyncSession = Depends(get_db),
):
    template = await db.get(Template, template_id)
    if not template:
        raise HTTPException(404, "Template not found")
    template.name = name
    template.body_template = body_template
    template.cta_type = cta_type
    template.cta_url = cta_url or None
    template.topic_type = topic_type
    template.is_active = is_active
    await db.commit()
    return RedirectResponse(url=f"/outlets/{template.outlet_id}/templates", status_code=303)


@router.post("/templates/{template_id}/delete")
async def delete_template(template_id: int, db: AsyncSession = Depends(get_db)):
    template = await db.get(Template, template_id)
    if not template:
        raise HTTPException(404, "Template not found")
    outlet_id = template.outlet_id
    await db.delete(template)
    await db.commit()
    return RedirectResponse(url=f"/outlets/{outlet_id}/templates", status_code=303)
