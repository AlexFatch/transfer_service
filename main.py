from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AliasChoices, BaseModel, Field

from fees import InvalidTransferAmountError, calculate_fee
from db import get_connection

TransferStatus = Literal["PENDING", "PAID", "FAILED", "CANCELLED"]

app = FastAPI(title="Wiremit Transfers API", version="0.1.0")


class CreateTransferRequest(BaseModel):
    customer_id: int = Field(
        ...,
        gt=0,
        validation_alias=AliasChoices("customerId", "customer_id"),
    )
    recipient_id: int = Field(
        ...,
        gt=0,
        validation_alias=AliasChoices("recipientId", "recipient_id"),
    )
    amount: Decimal


class TransferResponse(BaseModel):
    id: int
    customer_id: int
    recipient_id: int
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: TransferStatus
    created_at: datetime


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    messages = [
        f"{'.'.join(str(loc) for loc in err['loc'] if loc != 'body')}: {err['msg']}"
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "; ".join(messages) or "Invalid request payload."},
    )


@app.get("/health")
def health_check():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return {"status": "ok"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable: {exc}",
        )


@app.post("/transfers", response_model=TransferResponse, status_code=status.HTTP_201_CREATED)
def create_transfer(payload: CreateTransferRequest):
    try:
        fee = calculate_fee(payload.amount)
    except InvalidTransferAmountError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    total = (payload.amount + fee).quantize(Decimal("0.01"))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM customers WHERE id = %s", (payload.customer_id,))
            if cur.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Customer {payload.customer_id} does not exist.",
                )

            cur.execute(
                "SELECT id, customer_id FROM recipients WHERE id = %s",
                (payload.recipient_id,),
            )
            recipient = cur.fetchone()
            if recipient is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Recipient {payload.recipient_id} does not exist.",
                )
            if recipient["customer_id"] != payload.customer_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Recipient {payload.recipient_id} does not belong to customer {payload.customer_id}.",
                )

            cur.execute(
                """
                INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
                VALUES (%s, %s, %s, %s, %s, 'PENDING')
                RETURNING id, customer_id, recipient_id, amount, fee, total, status, created_at
                """,
                (payload.customer_id, payload.recipient_id, payload.amount, fee, total),
            )
            created = cur.fetchone()

    return created


@app.get("/transfers/{transfer_id}", response_model=TransferResponse)
def get_transfer(transfer_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
                FROM transfers
                WHERE id = %s
                """,
                (transfer_id,),
            )
            transfer = cur.fetchone()

    if transfer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transfer {transfer_id} not found.",
        )

    return transfer


@app.patch("/transfers/{transfer_id}/cancel", response_model=TransferResponse)
def cancel_transfer(transfer_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
                FROM transfers
                WHERE id = %s
                """,
                (transfer_id,),
            )
            transfer = cur.fetchone()

            if transfer is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Transfer {transfer_id} not found.",
                )

            if transfer["status"] != "PENDING":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Only PENDING transfers can be cancelled (current status: {transfer['status']}).",
                )

            cur.execute(
                """
                UPDATE transfers
                SET status = 'CANCELLED'
                WHERE id = %s
                RETURNING id, customer_id, recipient_id, amount, fee, total, status, created_at
                """,
                (transfer_id,),
            )
            updated = cur.fetchone()

    return updated


@app.get("/customers/{customer_id}/transfers", response_model=list[TransferResponse])
def list_customer_transfers(
    customer_id: int,
    status_filter: TransferStatus | None = Query(default=None, alias="status"),
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM customers WHERE id = %s", (customer_id,))
            if cur.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Customer {customer_id} not found.",
                )

            if status_filter is not None:
                cur.execute(
                    """
                    SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
                    FROM transfers
                    WHERE customer_id = %s AND status = %s
                    ORDER BY created_at DESC, id DESC
                    """,
                    (customer_id, status_filter),
                )
            else:
                cur.execute(
                    """
                    SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
                    FROM transfers
                    WHERE customer_id = %s
                    ORDER BY created_at DESC, id DESC
                    """,
                    (customer_id,),
                )
            transfers = cur.fetchall()

    return transfers