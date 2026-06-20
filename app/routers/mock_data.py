"""
Mock business data endpoints:
  POST /seed/mock-data         - seed customers/orders/payments
  GET  /customers               - list customers
  GET  /customers/{code}        - get a customer profile (via mock CRM API)
  GET  /orders/{code}           - get an order's status (via mock Orders API)
  GET  /payments/{order_code}   - get a payment's status (via mock Payments API)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer
from app.schemas import CustomerOut
from app.services.mock_apis import MockAPIError, get_customer_profile, get_order_status, get_payment_status
from app.services.seed import seed_mock_business_data

router = APIRouter(tags=["mock-business-data"])


@router.post("/seed/mock-data")
def seed_mock_data(db: Session = Depends(get_db)):
    """Seed the mock customers, orders, and payments described in the spec.

    Safe to call multiple times - records already present (matched by
    their unique code) are skipped, so this never creates duplicates.
    """
    counts = seed_mock_business_data(db)
    return {"message": "Mock business data seeded.", **counts}


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    """List all mock customers."""
    return db.query(Customer).order_by(Customer.id).all()


@router.get("/customers/{customer_code}")
def get_customer(customer_code: str, db: Session = Depends(get_db)):
    """Get a customer's profile via the mock CRM API (name, type, account
    status, past ticket count, risk flags)."""
    try:
        return get_customer_profile(db, customer_code)
    except MockAPIError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/orders/{order_code}")
def get_order(order_code: str, customer_code: str | None = None, db: Session = Depends(get_db)):
    """Get an order's status via the mock Orders API.

    Optionally pass ?customer_code=... to verify the order belongs to that
    customer (returns 404 if it belongs to someone else).
    """
    try:
        return get_order_status(db, order_code, customer_code=customer_code)
    except MockAPIError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/payments/{order_code}")
def get_payment(order_code: str, db: Session = Depends(get_db)):
    """Get the payment status for an order via the mock Payments API."""
    try:
        return get_payment_status(db, order_code)
    except MockAPIError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
