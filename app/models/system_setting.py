from app.models.base import Base
from pydantic import ConfigDict, Field


class SystemSetting(Base):
    company_name: str = Field(
        default="Askari Footwear Manufacturing",
        alias="companyName",
        max_length=150,
    )
    currency_symbol: str = Field(
        default="Rs.",
        alias="currencySymbol",
        max_length=10,
    )
    currency_code: str = Field(
        default="PKR",
        alias="currencyCode",
        max_length=10,
    )

    class Settings:
        name = "system_settings"
        keep_nulls = False

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
