import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field, SecretStr, StringConstraints

from app.schemas.common import ApiModel, InputModel, Name

# Accepts reserved names such as devpilot.local, which strict email validation refuses.
LoginEmail = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
NewEmail = Annotated[EmailStr, AfterValidator(str.lower)]


def _strong(value: SecretStr) -> SecretStr:
    text = value.get_secret_value()
    if not 10 <= len(text) <= 128:
        raise ValueError("Use between 10 and 128 characters.")
    if text.isalpha() or text.isdigit():
        raise ValueError("Mix letters with numbers or symbols.")
    return value


NewPassword = Annotated[SecretStr, AfterValidator(_strong)]


class RegisterIn(InputModel):
    full_name: Name
    email: NewEmail
    password: NewPassword
    organization_name: Name | None = None


class LoginIn(InputModel):
    email: LoginEmail
    password: SecretStr = Field(max_length=128)
    remember: bool = False


class ForgotPasswordIn(InputModel):
    email: LoginEmail


class ResetPasswordIn(InputModel):
    token: str = Field(min_length=20, max_length=200)
    password: NewPassword


class VerifyEmailIn(InputModel):
    token: str = Field(min_length=20, max_length=200)


class ChangePasswordIn(InputModel):
    current_password: SecretStr = Field(max_length=128)
    new_password: NewPassword


class ProfileIn(InputModel):
    full_name: Name


class UserOut(ApiModel):
    id: uuid.UUID
    email: str
    full_name: str
    email_verified_at: datetime | None
    created_at: datetime


class MembershipOut(BaseModel):
    id: uuid.UUID
    name: str
    role: str
    is_demo: bool


class MeOut(BaseModel):
    user: UserOut
    organizations: list[MembershipOut]


class MessageOut(BaseModel):
    message: str


class EmailMessageOut(MessageOut):
    # local_outbox means that no email was sent; the message is a file on this computer.
    delivery: Literal["email", "local_outbox"]
