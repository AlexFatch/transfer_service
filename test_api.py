from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
import pytest

import main as api_main


class FakeCursor:
    def __init__(self, store):
        self.store = store
        self._result = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        sql = " ".join(query.split()).upper()
        self._result = None

        if sql == "SELECT 1":
            self._result = {"?column?": 1}
        elif sql.startswith("SELECT ID FROM CUSTOMERS WHERE ID ="):
            cid = params[0]
            self._result = {"id": cid} if cid in self.store["customers"] else None
        elif sql.startswith("SELECT ID, CUSTOMER_ID FROM RECIPIENTS WHERE ID ="):
            rid = params[0]
            self._result = self.store["recipients"].get(rid)
        elif sql.startswith("INSERT INTO TRANSFERS"):
            cid, rid, amount, fee, total = params
            tid = self.store["next_id"]
            self.store["next_id"] += 1
            row = {
                "id": tid,
                "customer_id": cid,
                "recipient_id": rid,
                "amount": Decimal(str(amount)).quantize(Decimal("0.01")),
                "fee": Decimal(str(fee)).quantize(Decimal("0.01")),
                "total": Decimal(str(total)).quantize(Decimal("0.01")),
                "status": "PENDING",
                "created_at": datetime.now(timezone.utc),
            }
            self.store["transfers"][tid] = row
            self._result = row
        elif sql.startswith("SELECT ID, CUSTOMER_ID, RECIPIENT_ID, AMOUNT, FEE, TOTAL, STATUS, CREATED_AT FROM TRANSFERS WHERE ID ="):
            tid = params[0]
            self._result = self.store["transfers"].get(tid)
        elif sql.startswith("UPDATE TRANSFERS SET STATUS = 'CANCELLED' WHERE ID ="):
            tid = params[0]
            row = self.store["transfers"][tid]
            row["status"] = "CANCELLED"
            self._result = row
        elif sql.startswith("SELECT ID, CUSTOMER_ID, RECIPIENT_ID, AMOUNT, FEE, TOTAL, STATUS, CREATED_AT FROM TRANSFERS WHERE CUSTOMER_ID ="):
            cid = params[0]
            rows = [t for t in self.store["transfers"].values() if t["customer_id"] == cid]
            if len(params) == 2:
                status_val = params[1]
                rows = [t for t in rows if t["status"] == status_val]
            rows.sort(key=lambda r: r["id"], reverse=True)
            self._result = rows

    def fetchone(self):
        return self._result

    def fetchall(self):
        return self._result or []


class FakeConnection:
    def __init__(self, store):
        self.store = store

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def cursor(self):
        return FakeCursor(self.store)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


@pytest.fixture()
def client(monkeypatch):
    store = {
        "next_id": 10,
        "customers": {1: {"id": 1}, 2: {"id": 2}},
        "recipients": {
            101: {"id": 101, "customer_id": 1},
            201: {"id": 201, "customer_id": 2},
        },
        "transfers": {
            5: {
                "id": 5,
                "customer_id": 1,
                "recipient_id": 101,
                "amount": Decimal("100.00"),
                "fee": Decimal("3.00"),
                "total": Decimal("103.00"),
                "status": "PAID",
                "created_at": datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
            }
        },
    }

    @contextmanager
    def fake_get_connection():
        yield FakeConnection(store)

    monkeypatch.setattr(api_main, "get_connection", fake_get_connection)
    return TestClient(api_main.app)


def test_health_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_transfer_valid_201(client):
    res = client.post(
        "/transfers",
        json={"customer_id": 1, "recipient_id": 101, "amount": "50.00"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["fee"] == "2.00"
    assert body["total"] == "52.00"
    assert body["status"] == "PENDING"


def test_create_transfer_invalid_amount_400(client):
    res = client.post(
        "/transfers",
        json={"customer_id": 1, "recipient_id": 101, "amount": "5.00"},
    )
    assert res.status_code == 400


def test_create_transfer_wrong_recipient_owner_400(client):
    res = client.post(
        "/transfers",
        json={"customer_id": 1, "recipient_id": 201, "amount": "50.00"},
    )
    assert res.status_code == 400


def test_get_transfer_not_found_404(client):
    res = client.get("/transfers/9999")
    assert res.status_code == 404


def test_cancel_non_pending_transfer_409(client):
    res = client.patch("/transfers/5/cancel")
    assert res.status_code == 409


def test_list_customer_transfers_with_status_filter(client):
    client.post(
        "/transfers",
        json={"customer_id": 1, "recipient_id": 101, "amount": "25.00"},
    )
    res = client.get("/customers/1/transfers?status=PENDING")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["status"] == "PENDING"