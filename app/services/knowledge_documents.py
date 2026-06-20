"""
Knowledge base seed documents.

Six support policy documents for a small fake company, covering every
category referenced in the project spec. Written with clear, distinct
sections so chunking (by paragraph) produces chunks that are topically
coherent - this matters a lot for retrieval quality, since both the real
embedding path and the mock keyword-overlap path work chunk-by-chunk.
"""

KNOWLEDGE_DOCUMENTS = [
    {
        "title": "Refund Policy",
        "category": "refund",
        "content": """Refund Eligibility
Orders are eligible for a refund within 30 days of the delivery date, provided the item is unused, in its original packaging, and not on the non-refundable list below. Refunds for digital products and gift cards are not available under any circumstances.

Time Limits
Refund requests must be submitted within 30 days of delivery. Requests submitted after this window will not be approved automatically and require manual review by the support team.

Non-Refundable Items
The following items are not eligible for a refund: digital downloads, gift cards, personalized or custom-made products, and items marked "final sale" at the time of purchase.

Damaged Item Rule
If an item arrives damaged or defective, the customer is eligible for a full refund or replacement regardless of the 30-day window, as long as the damage is reported within 14 days of delivery with photo evidence.

Refund Processing Time
Approved refunds are processed within 5 to 7 business days and returned to the original payment method. Refunds above 300 USD require manager approval before processing and may take up to 10 business days.""",
    },
    {
        "title": "Return Policy",
        "category": "return",
        "content": """Return Window
Customers may return most items within 30 days of delivery for a refund or exchange. Items returned after 30 days are not eligible unless the item was defective on arrival.

Return Condition
Returned items must be unused, unworn, and in their original packaging with all tags attached. Items that show signs of use or damage not caused by shipping may be rejected or subject to a restocking fee.

Packaging Rule
Items must be returned in packaging that adequately protects them during transit. The original shipping box and inserts should be used whenever possible.

Return Shipping Rule
Return shipping is free for defective or incorrect items. For other returns (e.g. change of mind, wrong size), the customer is responsible for return shipping costs unless they are a VIP customer, in which case return shipping is always free.""",
    },
    {
        "title": "Shipping Policy",
        "category": "shipping",
        "content": """Standard Delivery Time
Standard shipping typically takes 5 to 7 business days within the country of origin. Delivery times may vary during peak seasons or due to weather disruptions.

Express Delivery Time
Express shipping takes 1 to 2 business days and is available for an additional fee at checkout. Express orders placed before 12pm local time ship the same day.

International Shipping
We ship to most countries internationally. International delivery typically takes 10 to 20 business days depending on customs processing in the destination country. Customers are responsible for any import duties or taxes.

Tracking Update Policy
Tracking numbers are issued once an order ships and may take up to 24 hours to show movement in the carrier's system. If tracking has not updated in more than 5 business days, this should be treated as a potential delay.

Lost Package Rule
If a package shows no tracking movement for more than 10 business days past the delivery estimate, it should be treated as lost. Lost packages are eligible for a full refund or replacement and should be escalated to the shipping carrier investigation process.""",
    },
    {
        "title": "Payment FAQ",
        "category": "payment",
        "content": """Failed Payment
If a payment fails, the order is not placed and no charge should appear on the customer's statement. Customers should be advised to check their card details, available balance, and try an alternate payment method.

Duplicate Charge
If a customer reports being charged twice for the same order, this should never be resolved by AI judgment alone. Duplicate charges must always be escalated to the billing team for manual verification and refund of the extra charge.

Card Decline
Card declines are usually caused by insufficient funds, an expired card, or the issuing bank flagging the transaction as suspicious. Customers should contact their card issuer if the problem persists after trying a different card.

Receipt Request
Customers can request a copy of their payment receipt at any time. Receipts include the order number, amount charged, payment method, and date of transaction.

Refund Payment Method
Refunds are always returned to the original payment method used for the purchase. Refunds cannot be redirected to a different card, bank account, or store credit unless explicitly approved by a manager.""",
    },
    {
        "title": "Account Help",
        "category": "account",
        "content": """Password Reset
Customers can reset their password using the "Forgot Password" link on the login page. A reset link is sent to the email on file and expires after 30 minutes for security reasons.

Locked Account
Accounts are automatically locked after 5 failed login attempts within an hour. Locked accounts are automatically unlocked after 24 hours, or a customer can request immediate unlocking after verifying their identity.

Change Email
Customers can change their email address from the account settings page after verifying their current password. A confirmation link is sent to the new email address before the change takes effect.

Suspicious Login
If a customer reports a suspicious login they did not authorize, this is a security-sensitive issue and should always be escalated to a human agent rather than handled automatically, since it may involve account compromise.

Account Deletion
Customers can request account deletion, which removes their personal data within 30 days in accordance with data protection requirements. Order history required for tax/legal purposes may be retained in anonymized form.""",
    },
    {
        "title": "Warranty Policy",
        "category": "warranty",
        "content": """Warranty Period
Most physical products carry a 12-month manufacturer warranty from the date of delivery. Some electronics carry an extended 24-month warranty, noted on the product page at the time of purchase.

Covered Items
The warranty covers manufacturing defects, premature hardware failure, and materials that do not match the product description. It does not cover cosmetic wear from normal use.

Exclusions
The warranty does not cover damage caused by accidents, misuse, unauthorized modifications, water damage outside of stated water-resistance ratings, or normal wear and tear.

Claim Process
To file a warranty claim, the customer should provide their order number, a description of the defect, and photo or video evidence. Approved claims result in a free repair or replacement; if neither is possible, a refund is issued.""",
    },
]
