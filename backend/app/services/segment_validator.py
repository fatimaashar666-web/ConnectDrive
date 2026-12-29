from datetime import date, datetime
from typing import Any


# Supported fields and their data types
SUPPORTED_FIELDS = {
    "contact.first_name": "text",
    "contact.last_name": "text",
    "contact.external_id": "text",
    "contact.status": "text",
    "contact.created_at": "date",

    "identity.email": "text",
    "identity.phone": "text",

    "subscription.email.status": "text",
    "subscription.push.status": "text",
    "subscription.sms.status": "text",

    "contact.custom_attributes": "json",
}


# Operators allowed for each data type
SUPPORTED_OPERATORS = {
    "text": {
        "equals",
        "not_equals",
        "contains",
        "not_contains",
        "in",
        "not_in",
        "exists",
        "not_exists",
    },
    "number": {
        "equals",
        "not_equals",
        "greater_than",
        "less_than",
        "between",
        "in",
        "not_in",
        "exists",
        "not_exists",
    },
    "date": {
        "equals",
        "not_equals",
        "greater_than",
        "less_than",
        "between",
        "exists",
        "not_exists",
    },
    "json": {
        "exists",
        "not_exists",
    },
}


def validate_segment_rule(
    field: str,
    operator: str,
    value: Any,
) -> None:
    """
    Validate one segment rule.

    Raises ValueError when the rule is invalid.
    """

    # 1. Check whether the field is supported.
    field_type = SUPPORTED_FIELDS.get(field)

    if field_type is None:
        # Allow custom attributes using dot notation.
        if field.startswith("contact.custom_attributes."):
            field_type = "text"
        else:
            raise ValueError(
                f"Unsupported segment field: {field}"
            )

    # 2. Check whether the operator is supported.
    allowed_operators = SUPPORTED_OPERATORS[field_type]

    if operator not in allowed_operators:
        raise ValueError(
            f"Operator '{operator}' is not allowed "
            f"for field '{field}'."
        )

    # 3. Operators that do not require a value.
    if operator in {"exists", "not_exists"}:
        return

    if value is None:
        raise ValueError(
            f"Operator '{operator}' requires a value."
        )

    # 4. Validate list values.
    if operator in {"in", "not_in"}:
        if not isinstance(value, list) or not value:
            raise ValueError(
                f"Operator '{operator}' requires a non-empty list."
            )
        return

    # 5. Validate range values.
    if operator == "between":
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError(
                "Operator 'between' requires exactly two values."
            )
        return

    # 6. Validate text values.
    if field_type == "text":
        if not isinstance(value, str):
            raise ValueError(
                f"Field '{field}' requires a text value."
            )

    # 7. Validate date values.
    if field_type == "date":
        if not isinstance(value, (str, date, datetime)):
            raise ValueError(
                f"Field '{field}' requires a date value."
            )
