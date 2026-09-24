import re
from app.schemas.base import CamelModel
from pydantic import Field, field_validator


class ChangePasswordRequest(CamelModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_complexity(cls, value: str) -> str:
        if not re.search(r"[A-Za-z]", value):
            raise ValueError("Password must contain at least one letter.")
        if not re.search(r"\d", value):
            raise ValueError("Password must contain at least one number.")
        if not re.search(r"[^A-Za-z0-9]", value):
            raise ValueError("Password must contain at least one special character.")
        return value


class ChangePasswordResponse(CamelModel):
    success: bool = True
    message: str = "Password changed successfully."


class UserUpdateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=128)


class SystemSettingsResponse(CamelModel):
    company_name: str = Field(..., alias="companyName")
    currency_symbol: str = Field(..., alias="currencySymbol")
    currency_code: str = Field(..., alias="currencyCode")


class SystemSettingsUpdateRequest(CamelModel):
    company_name: str = Field(..., min_length=2, max_length=150, alias="companyName")
    currency_symbol: str = Field(..., min_length=1, max_length=10, alias="currencySymbol")
    currency_code: str = Field(..., min_length=1, max_length=10, alias="currencyCode")