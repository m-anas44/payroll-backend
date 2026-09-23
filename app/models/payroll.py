from datetime import date, datetime
from decimal import Decimal
from typing import ClassVar

from app.core.utils import BsonDecimal, generate_public_id
from app.models.base import Base
from app.schemas.index import PayrollStatus
from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel


class Payroll(Base):
    payroll_public_id: str = Field(
        default_factory=lambda: generate_public_id("prl_"),
        alias="payrollPublicId",
    )

    payroll_month: int = Field(
        ...,
        ge=1,
        le=12,
        alias="payrollMonth",
    )

    payroll_year: int = Field(
        ...,
        ge=2000,
        alias="payrollYear",
    )

    period_start: date = Field(
        ...,
        alias="periodStart",
    )

    period_end: date = Field(
        ...,
        alias="periodEnd",
    )

    status: PayrollStatus = Field(
        default=PayrollStatus.DRAFT,
    )

    total_workers: int = Field(
        default=0,
        alias="totalWorkers",
        ge=0,
    )

    total_production_quantity: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalProductionQuantity",
        ge=Decimal(0),
    )

    total_production: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalProduction",
        ge=Decimal(0),
    )

    total_gross_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalGrossAmount",
        ge=Decimal(0),
    )

    total_deduction: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalDeduction",
        ge=Decimal(0),
    )

    total_net_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalNetAmount",
        ge=Decimal(0),
    )

    generated_by: PydanticObjectId = Field(
        ...,
        alias="generatedBy",
    )

    generated_at: datetime | None = Field(
        default=None,
        alias="generatedAt",
    )

    class Settings:
        name = "payrolls"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("payrollPublicId", 1)],
                unique=True,
            ),
            IndexModel(
                [
                    ("payrollYear", 1),
                    ("payrollMonth", 1),
                ],
                unique=True,
            ),
            IndexModel(
                [("status", 1)],
            ),
            IndexModel(
                [("generatedAt", -1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
