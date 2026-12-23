from fastapi import APIRouter

from app.api.deps import ClientIp, CurrentIdentity, Db
from app.core import rate_limit
from app.schemas.auth import ChangePasswordIn, MessageOut, ProfileIn, UserOut
from app.services import auth

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me")
async def update_profile(data: ProfileIn, identity: CurrentIdentity, db: Db) -> UserOut:
    identity.user.full_name = data.full_name
    await db.commit()
    return UserOut.model_validate(identity.user)


@router.post("/me/password")
async def change_password(
    data: ChangePasswordIn, identity: CurrentIdentity, db: Db, ip: ClientIp
) -> MessageOut:
    await rate_limit.enforce("change-password", str(identity.user.id), limit=8, window=900)
    await auth.change_password(
        db,
        identity.user,
        identity.session.id,
        data.current_password.get_secret_value(),
        data.new_password.get_secret_value(),
        ip,
    )
    return MessageOut(message="Password changed. Other devices were signed out.")
