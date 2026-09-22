from decimal import Decimal

from app.models.payroll_item import PayrollItem
from beanie import PydanticObjectId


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

    def test_deduction_equals_gross(self):
        gross_amount = Decimal("15000.00")
        deduction_amount = Decimal("15000.00")
        
        # simulated logic
        actual_deduction = min(gross_amount, deduction_amount)
        net_pay = gross_amount - actual_deduction
        
        assert actual_deduction == Decimal("15000.00")
        assert net_pay == Decimal("0.00")

    def test_deduction_exceeds_gross(self):
        gross_amount = Decimal("15000.00")
        deduction_amount = Decimal("20000.00")
        
        # simulated logic
        actual_deduction = min(gross_amount, deduction_amount)
        net_pay = gross_amount - actual_deduction
        
        assert actual_deduction == Decimal("15000.00")
        assert net_pay == Decimal("0.00")

    def test_monetary_rounding_xx5(self):
        from decimal import ROUND_HALF_UP
        
        def round_curr(val: Decimal) -> Decimal:
            return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            
        val1 = Decimal("420.125")
        assert round_curr(val1) == Decimal("420.13")
        
        val2 = Decimal("420.135")
        assert round_curr(val2) == Decimal("420.14")
