from app.schemas.base import CamelModel
from pydantic import Field


class ChangePasswordRequest(CamelModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordResponse(CamelModel):
    success: bool = True
    message: str = "Password changed successfully."


class SystemSettingsResponse(CamelModel):
    company_name: str = Field(..., alias="companyName")
    currency_symbol: str = Field(..., alias="currencySymbol")
    currency_code: str = Field(..., alias="currencyCode")


class SystemSettingsUpdateRequest(CamelModel):
    company_name: str = Field(..., min_length=2, max_length=150, alias="companyName")
    currency_symbol: str = Field(..., min_length=1, max_length=10, alias="currencySymbol")
    currency_code: str = Field(..., min_length=1, max_length=10, alias="currencyCode")
