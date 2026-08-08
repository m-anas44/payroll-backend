from decimal import Decimal

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import PayrollItemStatus


class PayrollItem(Base):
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

    working_days: Decimal = Field(
        default=Decimal("0"),
        alias="workingDays",
        ge=0,
    )

    sunday_days: Decimal = Field(
        default=Decimal("0"),
        alias="sundayDays",
        ge=0,
    )

    total_days: Decimal = Field(
        default=Decimal("0"),
        alias="totalDays",
        ge=0,
    )

    production_amount: Decimal = Field(
        default=Decimal("0"),
        alias="productionAmount",
        ge=0,
    )

    other_earnings: Decimal = Field(
        default=Decimal("0"),
        alias="otherEarnings",
        ge=0,
    )

    allowance_amount: Decimal = Field(
        default=Decimal("0"),
        alias="allowanceAmount",
        ge=0,
    )

    minimum_wage_adjustment: Decimal = Field(
        default=Decimal("0"),
        alias="minimumWageAdjustment",
        ge=0,
    )

    gross_amount: Decimal = Field(
        default=Decimal("0"),
        alias="grossAmount",
        ge=0,
    )

    deduction_amount: Decimal = Field(
        default=Decimal("0"),
        alias="deductionAmount",
        ge=0,
    )

    advance_amount: Decimal = Field(
        default=Decimal("0"),
        alias="advanceAmount",
        ge=0,
    )

    eobi_amount: Decimal = Field(
        default=Decimal("0"),
        alias="eobiAmount",
        ge=0,
    )

    other_deductions: Decimal = Field(
        default=Decimal("0"),
        alias="otherDeductions",
        ge=0,
    )

    net_amount: Decimal = Field(
        default=Decimal("0"),
        alias="netAmount",
        ge=0,
    )

    status: PayrollItemStatus = Field(
        default=PayrollItemStatus.GENERATED,
    )

    class Settings:
        name = "payroll_items"
        keep_nulls = False

        indexes = [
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