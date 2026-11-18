"""Shared internal identity validation and controlled email-index setup."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, ValidationError, field_validator

EMAIL_INDEX = "uq_internal_users_email"
_EMAIL = TypeAdapter(EmailStr)
RoleName = Literal["recruiter", "hiring_manager", "interviewer", "administrator"]


def normalize_email(value: str) -> str:
    return value.strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


class RoleAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    roles: list[RoleName] = Field(min_length=1, max_length=4)

    @field_validator("roles")
    @classmethod
    def unique_roles(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Roles must be unique")
        return value


class UserCreate(RoleAssignment):
    email: EmailStr = Field(max_length=254)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=12, max_length=128, repr=False)

    @field_validator("password")
    @classmethod
    def password_byte_limit(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password exceeds bcrypt byte limit")
        return value

    @field_validator("display_name")
    @classmethod
    def valid_display_name(cls, value):
        if not value.strip():
            raise ValueError("Display name must not be blank")
        return value.strip()


class UserIndexError(Exception):
    """The required email index is missing or incompatible."""


class UserDataConflict(Exception):
    """Existing identity data needs separately authorized remediation."""


def verify_user_indexes(collection) -> None:
    index = collection.index_information().get(EMAIL_INDEX)
    if (
        index is None
        or list(index.get("key", [])) != [("email", 1)]
        or index.get("unique") is not True
        or index.get("sparse", False)
        or "expireAfterSeconds" in index
        or "partialFilterExpression" in index
        or index.get("collation", {}).get("locale", "simple") != "simple"
    ):
        raise UserIndexError() from None


def prepare_user_indexes(collection) -> None:
    """Validate legacy data and create only the approved missing index."""
    if not collection.write_concern.acknowledged:
        raise UserIndexError() from None
    seen = set()
    for user in collection.find({}, {"email": 1}):
        email = user.get("email")
        try:
            canonical = normalize_email(_EMAIL.validate_python(email))
        except ValidationError:
            raise UserDataConflict() from None
        if len(canonical) > 254 or email != canonical or canonical in seen:
            raise UserDataConflict() from None
        seen.add(canonical)
    if EMAIL_INDEX not in collection.index_information():
        collection.create_index("email", unique=True, name=EMAIL_INDEX, collation={"locale": "simple"})
    verify_user_indexes(collection)
