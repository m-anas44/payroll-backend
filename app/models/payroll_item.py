from decimal import Decimal
from typing import ClassVar

from app.core.utils import BsonDecimal, generate_public_id
from app.models.base import Base
from app.schemas.index import PayrollItemStatus
from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel


class PayrollItem(Base):
    payroll_item_public_id: str = Field(
        default_factory=lambda: generate_public_id("pri_"),
        alias="payrollItemPublicId",
    )

    payroll_id: PydanticObjectId = Field(
        ...,
        alias="payrollId",
    )

    worker_id: PydanticObjectId = Field(
        ...,
        alias="workerId",
    )

    department_id: PydanticObjectId = Field(
        ...,
        alias="departmentId",
    )

    working_days: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="workingDays",
        ge=Decimal(0),
    )

    sunday_days: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="sundayDays",
        ge=Decimal(0),
    )

    total_days: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="totalDays",
        ge=Decimal(0),
    )

    production_quantity: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="productionQuantity",
        ge=Decimal(0),
    )

    production_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="productionAmount",
        ge=Decimal(0),
    )

    other_earnings: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="otherEarnings",
        ge=Decimal(0),
    )

    allowance_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="allowanceAmount",
        ge=Decimal(0),
    )

    minimum_wage_adjustment: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="minimumWageAdjustment",
        ge=Decimal(0),
    )

    gross_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="grossAmount",
        ge=Decimal(0),
    )

    deduction_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="deductionAmount",
        ge=Decimal(0),
    )

    advance_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="advanceAmount",
        ge=Decimal(0),
    )

    eobi_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="eobiAmount",
        ge=Decimal(0),
    )

    other_deductions: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="otherDeductions",
        ge=Decimal(0),
    )

    net_amount: BsonDecimal = Field(
        default=Decimal("0.0"),
        alias="netAmount",
        ge=Decimal(0),
    )

    status: PayrollItemStatus = Field(
        default=PayrollItemStatus.GENERATED,
    )

    class Settings:
        name = "payroll_items"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("payrollItemPublicId", 1)],
                unique=True,
            ),
            IndexModel(
                [
                    ("payrollId", 1),
                    ("workerId", 1),
                ],
                unique=True,
            ),
            IndexModel(
                [("payrollId", 1)],
            ),
            IndexModel(
                [("workerId", 1)],
            ),
            IndexModel(
                [("departmentId", 1)],
            ),
            IndexModel(
                [("status", 1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )