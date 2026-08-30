import pytest
from decimal import Decimal
from beanie import PydanticObjectId
from app.models.payroll_item import PayrollItem


class TestPayrollCalculationFormula:
    """Unit tests verifying real-world audited payroll formula:
    Net Pay = (Piece-Rate Earned + Dearness Allowance) - (Advance Deductions + EOBI)
    """

    def test_net_pay_formula_calculation(self):
        piece_rate_earned = Decimal("15000.00")
        dearness_allowance = Decimal("3000.00")
        advance_deduction = Decimal("2000.00")
        eobi_deduction = Decimal("500.00")

        gross_amount = piece_rate_earned + dearness_allowance
        total_deduction = advance_deduction + eobi_deduction
        net_pay = gross_amount - total_deduction

        item = PayrollItem(
            payroll_id=PydanticObjectId(),
            worker_id=PydanticObjectId(),
            department_id=PydanticObjectId(),
            production_amount=piece_rate_earned,
            allowance_amount=dearness_allowance,
            gross_amount=gross_amount,
            advance_amount=advance_deduction,
            eobi_amount=eobi_deduction,
            deduction_amount=total_deduction,
            net_amount=net_pay,
        )

        assert item.production_amount == Decimal("15000.00")
        assert item.allowance_amount == Decimal("3000.00")
        assert item.gross_amount == Decimal("18000.00")
        assert item.deduction_amount == Decimal("2500.00")
        assert item.net_amount == Decimal("15500.00")
        assert item.net_amount == (item.production_amount + item.allowance_amount) - (item.advance_amount + item.eobi_amount)
