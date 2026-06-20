"""
Mock business APIs: CRM, Orders, Payments.

These simulate the real systems a support agent would integrate with.
Each function looks up data already seeded into the database (see
app/services/seed.py) by its public code (CUST-xxxx / ORD-xxxx /
PAY-xxxx), and returns either a structured result or raises a
MockAPIError - never invents data for a code that doesn't exist.

This is what makes the agent (Phase 5) a real *agentic workflow* rather
than a chatbot: it calls these functions instead of guessing.
"""

from typing import Optional

from sqlalchemy.orm import Session

from app.models import Customer, Order, Payment


class MockAPIError(Exception):
    """Raised when a mock API lookup fails (not found, no payment on file, etc.)."""


# ---------------------------------------------------------------------------
# Mock CRM
# ---------------------------------------------------------------------------

def get_customer_profile(db: Session, customer_code: str) -> dict:
    """Look up a customer's profile by their public code (e.g. CUST-1001).

    Returns: name, customer_type, account_status, past_tickets count, risk_flags.
    Raises MockAPIError if the customer code doesn't exist.
    """
    customer = db.query(Customer).filter(Customer.customer_code == customer_code).first()
    if not customer:
        raise MockAPIError(f"No customer found with code '{customer_code}'.")

    # Avoid a circular import at module load time.
    from app.models import Ticket

    past_tickets = db.query(Ticket).filter(Ticket.customer_id == customer.id).count()

    risk_flags = []
    if customer.account_status.value != "active":
        risk_flags.append(f"account_status={customer.account_status.value}")
    if customer.customer_type.value == "suspended":
        risk_flags.append("customer_type=suspended")
    if customer.customer_type.value == "frequent_tickets":
        risk_flags.append("customer_type=frequent_tickets")

    return {
        "customer_code": customer.customer_code,
        "name": customer.name,
        "customer_type": customer.customer_type.value,
        "account_status": customer.account_status.value,
        "past_tickets": past_tickets,
        "risk_flags": risk_flags,
    }


# ---------------------------------------------------------------------------
# Mock Orders API
# ---------------------------------------------------------------------------

def get_order_status(db: Session, order_code: str, customer_code: Optional[str] = None) -> dict:
    """Look up an order's status by its public code (e.g. ORD-1001).

    If `customer_code` is provided, the order must belong to that customer
    (prevents looking up someone else's order) - raises MockAPIError if it
    belongs to a different customer.
    Raises MockAPIError if the order code doesn't exist.
    """
    order = db.query(Order).filter(Order.order_code == order_code).first()
    if not order:
        raise MockAPIError(f"No order found with code '{order_code}'.")

    if customer_code:
        customer = db.query(Customer).filter(Customer.customer_code == customer_code).first()
        if not customer or order.customer_id != customer.id:
            raise MockAPIError(f"Order '{order_code}' does not belong to customer '{customer_code}'.")

    payment_status = order.payment.status.value if order.payment else None

    return {
        "order_code": order.order_code,
        "status": order.status.value,
        "tracking_number": order.tracking_number,
        "carrier": order.carrier,
        "delivery_estimate": order.delivery_estimate,
        "total_amount": order.total_amount,
        "currency": order.currency,
        "payment_status": payment_status,
    }


# ---------------------------------------------------------------------------
# Mock Payments API
# ---------------------------------------------------------------------------

def get_payment_status(db: Session, order_code: str) -> dict:
    """Look up the payment status for an order's payment, by order code.

    Raises MockAPIError if the order doesn't exist or has no payment on file.
    """
    order = db.query(Order).filter(Order.order_code == order_code).first()
    if not order:
        raise MockAPIError(f"No order found with code '{order_code}'.")

    if not order.payment:
        raise MockAPIError(f"No payment record found for order '{order_code}'.")

    payment = order.payment
    return {
        "payment_code": payment.payment_code,
        "order_code": order.order_code,
        "status": payment.status.value,
        "amount": payment.amount,
        "currency": payment.currency,
        "payment_method": payment.payment_method,
        "refund_status": payment.refund_status,
    }
