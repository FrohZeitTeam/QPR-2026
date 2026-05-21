from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.auth import _set_cookies
from app.core.auth import CurrentContext, get_current_context, require_role
from app.core.rate_limit import limiter
from app.core.settings import settings
from app.db.session import get_db
from app.repositories.user_repository import get_user_by_id, list_org_members
from app.schemas.org import (
    MemberInviteRequest,
    MemberRoleUpdateRequest,
    OrgOnboardRequest,
    OrgResponse,
    OrgUpdateRequest,
)
from app.schemas.user import UserResponse
from app.services import org_service

router = APIRouter(prefix="/api/org", tags=["org"])


def _req_meta(request: Request) -> tuple[str | None, str | None, str | None]:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    device = request.headers.get("x-device-name")
    return ua, ip, device


@router.post("/onboard", status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.login_rate_limit)
def onboard(
    request: Request,
    payload: OrgOnboardRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    ua, ip, device = _req_meta(request)
    result = org_service.onboard_organization(
        db,
        org_name=payload.org_name,
        pruefteil=payload.pruefteil,
        email=payload.email,
        password=payload.password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        phone=payload.phone,
        user_agent=ua,
        ip_address=ip,
        device_name=device,
    )
    _set_cookies(response, result["access_token"], result["refresh_token"])
    return {"user": UserResponse.model_validate(result["user"])}


@router.get("", response_model=OrgResponse)
def get_org(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return org_service.get_org(db, ctx.org_id)


@router.patch("", response_model=OrgResponse)
def patch_org(
    payload: OrgUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    return org_service.patch_org(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        name=payload.name,
        pruefteil=payload.pruefteil,
        ik_number=payload.ik_number,
        street=payload.street,
        postal_code=payload.postal_code,
        city=payload.city,
        country=payload.country,
        contact_email=payload.contact_email,
    )


@router.get("/members", response_model=list[UserResponse])
def get_members(
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return list_org_members(db, ctx.org_id)


@router.post("/members/invite", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: MemberInviteRequest,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    return org_service.invite_member(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        email=payload.email,
        password=payload.password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=payload.role,
        phone=payload.phone,
    )


@router.patch("/members/{user_id}", response_model=UserResponse)
def update_member_role(
    user_id: int,
    payload: MemberRoleUpdateRequest,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    return org_service.update_member_role(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        target_user_id=user_id,
        role=payload.role,
    )


@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_member(
    user_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber")),
    db: Session = Depends(get_db),
):
    org_service.deactivate_member(
        db,
        org_id=ctx.org_id,
        actor=ctx.user,
        target_user_id=user_id,
    )
    return None
