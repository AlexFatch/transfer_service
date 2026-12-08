from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

MIN_TRANSFER_AMOUNT = Decimal("10.00")
MAX_TRANSFER_AMOUNT = Decimal("1000.00")
FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
TWO_PLACES = Decimal("0.01")


class InvalidTransferAmountError(ValueError):
    """Raised when a transfer amount is outside allowed bounds or invalid."""


def calculate_fee(amount: Decimal | int | float | str) -> Decimal:
    """Calculate the transfer fee (3% of amount, minimum USD 2.00) for USD 10-1,000."""
    try:
        dec_amount = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidTransferAmountError("Amount must be a valid number.") from exc

    if dec_amount.is_nan() or dec_amount.is_infinite():
        raise InvalidTransferAmountError("Amount must be a finite number.")

    if dec_amount < MIN_TRANSFER_AMOUNT or dec_amount > MAX_TRANSFER_AMOUNT:
        raise InvalidTransferAmountError(
            f"Amount must be between {MIN_TRANSFER_AMOUNT} and {MAX_TRANSFER_AMOUNT} USD."
        )

    raw_fee = dec_amount * FEE_RATE
    fee = max(raw_fee, MIN_FEE)
    return fee.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)