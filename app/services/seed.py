"""
Seeding service for mock business data.

Creates Customer/Order/Payment rows from app.services.mock_data, skipping
records that already exist (matched by their unique code), so this is safe
to call multiple times without creating duplicates.
"""

from sqlalchemy.orm import Session

from app.models import Customer, Order, Payment
from app.services.mock_data import MOCK_CUSTOMERS, MOCK_ORDERS, MOCK_PAYMENTS


def seed_mock_business_data(db: Session) -> dict[str, int]:
    """Seed customers, orders, and payments. Returns counts of newly created rows."""
    created_customers = _seed_customers(db)
    created_orders = _seed_orders(db)
    created_payments = _seed_payments(db)

    return {
        "customers_created": created_customers,
        "orders_created": created_orders,
        "payments_created": created_payments,
    }


def _seed_customers(db: Session) -> int:
    created = 0
    for data in MOCK_CUSTOMERS:
        existing = db.query(Customer).filter(Customer.customer_code == data["customer_code"]).first()
        if existing:
            continue
        db.add(Customer(**data))
        created += 1
    db.commit()
    return created


def _seed_orders(db: Session) -> int:
    created = 0
    for data in MOCK_ORDERS:
        existing = db.query(Order).filter(Order.order_code == data["order_code"]).first()
        if existing:
            continue

        customer = db.query(Customer).filter(Customer.customer_code == data["customer_code"]).first()
        if not customer:
            continue  # customer must be seeded first

        order_data = {k: v for k, v in data.items() if k != "customer_code"}
        db.add(Order(customer_id=customer.id, **order_data))
        created += 1
    db.commit()
    return created


def _seed_payments(db: Session) -> int:
    created = 0
    for data in MOCK_PAYMENTS:
        existing = db.query(Payment).filter(Payment.payment_code == data["payment_code"]).first()
        if existing:
            continue

        order = db.query(Order).filter(Order.order_code == data["order_code"]).first()
        if not order:
            continue  # order must be seeded first

        payment_data = {k: v for k, v in data.items() if k != "order_code"}
        db.add(Payment(order_id=order.id, **payment_data))
        created += 1
    db.commit()
    return created
