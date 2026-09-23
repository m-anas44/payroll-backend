from app.models.base import Base
from pydantic import ConfigDict, Field, field_validator


class SystemSetting(Base):
    company_name: str = Field(
        ...,
        min_length=2,
        max_length=150,
        alias="companyName",
    )
    currency_symbol: str = Field(
        default="Rs.",
        min_length=1,
        max_length=10,
        alias="currencySymbol",
    )
    currency_code: str = Field(
        default="PKR",
        min_length=1,
        max_length=10,
        alias="currencyCode",
    )

    @field_validator("company_name", "currency_symbol", "currency_code")
    @classmethod
    def clean_and_normalize(cls, val: str, info) -> str:
        cleaned = val.strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} cannot be empty or blank whitespace.")
        if info.field_name == "currency_code":
            return cleaned.upper()
        return cleaned

    class Settings:
        name = "system_settings"
        keep_nulls = False

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
    )