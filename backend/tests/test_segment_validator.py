from app.services.segment_validator import validate_segment_rule


def test_valid_text_rule():
    validate_segment_rule(
        field="contact.status",
        operator="equals",
        value="active",
    )


def test_valid_custom_attribute_rule():
    validate_segment_rule(
        field="contact.custom_attributes.city",
        operator="equals",
        value="Karachi",
    )


def test_valid_list_rule():
    validate_segment_rule(
        field="contact.status",
        operator="in",
        value=["active", "archived"],
    )


def test_invalid_field():
    try:
        validate_segment_rule(
            field="contact.password",
            operator="equals",
            value="12345",
        )
    except ValueError:
        return

    raise AssertionError("Unsupported field should raise ValueError")


def test_invalid_operator():
    try:
        validate_segment_rule(
            field="contact.status",
            operator="greater_than",
            value=10,
        )
    except ValueError:
        return

    raise AssertionError("Invalid operator should raise ValueError")


def test_missing_value():
    try:
        validate_segment_rule(
            field="contact.status",
            operator="equals",
            value=None,
        )
    except ValueError:
        return

    raise AssertionError("Missing value should raise ValueError")


if __name__ == "__main__":
    test_valid_text_rule()
    test_valid_custom_attribute_rule()
    test_valid_list_rule()
    test_invalid_field()
    test_invalid_operator()
    test_missing_value()

    print("All segment validator tests passed!")


