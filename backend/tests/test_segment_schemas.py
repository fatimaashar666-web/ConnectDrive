
from pydantic import ValidationError

from app.schemas.segment import (
    SegmentCreate,
    SegmentRuleCreate,
)


def test_segment_create():
    segment = SegmentCreate(
        name="Karachi Customers",
        description="Customers from Karachi",
    )

    assert segment.name == "Karachi Customers"
    assert segment.segment_type == "dynamic"


def test_segment_rule_create():
    rule = SegmentRuleCreate(
        field="contact.custom_attributes.city",
        operator="equals",
        value={"value": "Karachi"},
    )

    assert rule.field == "contact.custom_attributes.city"
    assert rule.value["value"] == "Karachi"


def test_invalid_segment_field():
    try:
        SegmentRuleCreate(
            field="contact.invalid_field",
            operator="equals",
            value={"value": "test"},
        )
    except ValueError:
        return

    raise AssertionError("Invalid segment field was accepted.")


def test_invalid_operator():
    try:
        SegmentRuleCreate(
            field="contact.first_name",
            operator="greater_than",
            value={"value": "Ali"},
        )
    except ValueError:
        return

    raise AssertionError("Invalid operator was accepted.")


def test_missing_rule_value():
    try:
        SegmentRuleCreate(
            field="contact.first_name",
            operator="equals",
            value={},
        )
    except ValidationError:
        return

    raise AssertionError("Missing rule value was accepted.")


if __name__ == "__main__":
    tests = [
        test_segment_create,
        test_segment_rule_create,
        test_invalid_segment_field,
        test_invalid_operator,
        test_missing_rule_value,
    ]

    for test in tests:
        test()
        print(f"PASSED: {test.__name__}")

    print("\nAll segment schema tests passed!")


