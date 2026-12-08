from decimal import Decimal
import pytest

from fees import InvalidTransferAmountError, calculate_fee


@pytest.mark.parametrize(
    ("amount", "expected_fee"),
    [
        ("10.00", Decimal("2.00")),    # 3% = 0.30 -> clamped to 2.00
        ("50.00", Decimal("2.00")),    # 3% = 1.50 -> clamped to 2.00
        ("66.67", Decimal("2.00")),    # 3% = 2.0001 -> rounds to 2.00
        ("100.00", Decimal("3.00")),   # 3% = 3.00
        ("1000.00", Decimal("30.00")), # 3% = 30.00
    ],
)
def test_calculate_fee_expected_cases(amount, expected_fee):
    assert calculate_fee(amount) == expected_fee


@pytest.mark.parametrize("invalid_amount", ["9.99", "0", "-50", "1000.01", "1500", "abc"])
def test_calculate_fee_invalid_amounts(invalid_amount):
    with pytest.raises(InvalidTransferAmountError):
        calculate_fee(invalid_amount)