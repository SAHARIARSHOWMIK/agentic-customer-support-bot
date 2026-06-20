"""
Mock business data.

Defines a small fake company's customers, orders, and payments, covering
every status called out in the project spec, so every demo scenario
(simple FAQ, order status, refund, duplicate charge, angry complaint,
unknown policy) has realistic data to operate on.

This is plain data (list of dicts) - app/services/seed.py turns it into
database rows, and app/services/mock_apis.py (Phase 2 continued) reads
from the database to answer tool calls.
"""

# ---------------------------------------------------------------------------
# Customers - one of each type from the spec
# ---------------------------------------------------------------------------

MOCK_CUSTOMERS = [
    {
        "customer_code": "CUST-1001",
        "name": "Alex Johnson",
        "email": "alex.johnson@example.com",
        "customer_type": "normal",
        "account_status": "active",
    },
    {
        "customer_code": "CUST-1002",
        "name": "Priya Sharma",
        "email": "priya.sharma@example.com",
        "customer_type": "vip",
        "account_status": "active",
    },
    {
        "customer_code": "CUST-1003",
        "name": "Marcus Lee",
        "email": "marcus.lee@example.com",
        "customer_type": "suspended",
        "account_status": "suspended",
    },
    {
        "customer_code": "CUST-1004",
        "name": "Sofia Garcia",
        "email": "sofia.garcia@example.com",
        "customer_type": "new",
        "account_status": "active",
    },
    {
        "customer_code": "CUST-1005",
        "name": "Daniel Kim",
        "email": "daniel.kim@example.com",
        "customer_type": "frequent_tickets",
        "account_status": "active",
    },
    {
        "customer_code": "CUST-1006",
        "name": "Emma Wilson",
        "email": "emma.wilson@example.com",
        "customer_type": "normal",
        "account_status": "locked",
    },
]


# ---------------------------------------------------------------------------
# Orders - one of each status from the spec, linked to customers above
# ---------------------------------------------------------------------------

MOCK_ORDERS = [
    {
        "order_code": "ORD-1001",
        "customer_code": "CUST-1001",
        "status": "shipped",
        "tracking_number": "1Z999AA10123456784",
        "carrier": "UPS",
        "delivery_estimate": "2026-06-20",
        "total_amount": 89.99,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1002",
        "customer_code": "CUST-1002",
        "status": "delivered",
        "tracking_number": "1Z999AA10123456999",
        "carrier": "FedEx",
        "delivery_estimate": "2026-06-10",
        "total_amount": 450.00,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1003",
        "customer_code": "CUST-1003",
        "status": "delayed",
        "tracking_number": "1Z999AA10123457111",
        "carrier": "USPS",
        "delivery_estimate": "2026-06-25",
        "total_amount": 35.50,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1004",
        "customer_code": "CUST-1004",
        "status": "processing",
        "tracking_number": None,
        "carrier": None,
        "delivery_estimate": "2026-06-22",
        "total_amount": 120.00,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1005",
        "customer_code": "CUST-1005",
        "status": "cancelled",
        "tracking_number": None,
        "carrier": None,
        "delivery_estimate": None,
        "total_amount": 75.25,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1006",
        "customer_code": "CUST-1001",
        "status": "lost",
        "tracking_number": "1Z999AA10123457555",
        "carrier": "UPS",
        "delivery_estimate": "2026-06-05",
        "total_amount": 310.00,
        "currency": "USD",
    },
    {
        "order_code": "ORD-1007",
        "customer_code": "CUST-1006",
        "status": "return_requested",
        "tracking_number": "1Z999AA10123457888",
        "carrier": "DHL",
        "delivery_estimate": "2026-06-08",
        "total_amount": 60.00,
        "currency": "USD",
    },
]


# ---------------------------------------------------------------------------
# Payments - one of each status from the spec, linked to orders above
# ---------------------------------------------------------------------------

MOCK_PAYMENTS = [
    {
        "payment_code": "PAY-2001",
        "order_code": "ORD-1001",
        "status": "paid",
        "amount": 89.99,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": None,
    },
    {
        "payment_code": "PAY-2002",
        "order_code": "ORD-1002",
        "status": "paid",
        "amount": 450.00,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": None,
    },
    {
        "payment_code": "PAY-2003",
        "order_code": "ORD-1003",
        "status": "failed",
        "amount": 35.50,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": None,
    },
    {
        "payment_code": "PAY-2004",
        "order_code": "ORD-1004",
        "status": "pending",
        "amount": 120.00,
        "currency": "USD",
        "payment_method": "bank_transfer",
        "refund_status": None,
    },
    {
        "payment_code": "PAY-2005",
        "order_code": "ORD-1005",
        "status": "refunded",
        "amount": 75.25,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": "completed",
    },
    {
        "payment_code": "PAY-2006",
        "order_code": "ORD-1006",
        "status": "duplicate_charge",
        "amount": 310.00,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": "requested",
    },
    {
        "payment_code": "PAY-2007",
        "order_code": "ORD-1007",
        "status": "chargeback",
        "amount": 60.00,
        "currency": "USD",
        "payment_method": "card",
        "refund_status": None,
    },
]
