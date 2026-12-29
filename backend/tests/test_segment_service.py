import unittest
from typing import Any
from types import SimpleNamespace

from sqlalchemy.dialects import postgresql

from app.services.segment_service import (
    build_rule_condition,
    build_segment_conditions,
)


def make_rule(field, operator, value, logical_group=0, position=0) -> Any:
    return SimpleNamespace(
        field=field,
        operator=operator,
        value={"value": value},
        logical_group=logical_group,
        position=position,
    )


class TestSegmentService(unittest.TestCase):

    def compile_condition(self, condition):
        return str(
            condition.compile(
                dialect=postgresql.dialect(),
                compile_kwargs={"literal_binds": True},
            )
        )

    def test_contact_field_condition(self):
        rule = make_rule("contact.first_name", "equals", "Ali")
        condition = build_rule_condition(rule)

        self.assertIn("contacts.first_name", self.compile_condition(condition))

    def test_email_identity_condition(self):
        rule = make_rule("identity.email", "exists", None)
        condition = build_rule_condition(rule)

        self.assertIn("contact_identities", self.compile_condition(condition))

    def test_push_subscription_condition(self):
        rule = make_rule(
            "subscription.push.status",
            "equals",
            "subscribed",
        )
        condition = build_rule_condition(rule)

        self.assertIn("subscriptions", self.compile_condition(condition))

    def test_invalid_field(self):
        rule = make_rule("contact.password", "equals", "123")

        with self.assertRaises(ValueError):
            build_rule_condition(rule)

    def test_and_or_grouping(self):
        rules = [
            make_rule("contact.first_name", "equals", "Ali", 0),
            make_rule("contact.last_name", "equals", "Khan", 0),
            make_rule("contact.status", "equals", "active", 1),
        ]

        condition = build_segment_conditions(rules)
        sql = self.compile_condition(condition)

        self.assertIn(" OR ", sql)
        self.assertIn(" AND ", sql)

    def test_email_not_equals_uses_not_exists(self):
        rule = make_rule(
            "identity.email",
            "not_equals",
            "ali@gmail.com",
        )
        condition = build_rule_condition(rule)
        sql = self.compile_condition(condition)

        self.assertIn("NOT (EXISTS", sql)
        self.assertIn("ali@gmail.com", sql)

    def test_email_not_contains_uses_not_exists(self):
        rule = make_rule(
            "identity.email",
            "not_contains",
            "example.com",
        )
        condition = build_rule_condition(rule)
        sql = self.compile_condition(condition)

        self.assertIn("NOT (EXISTS", sql)
        self.assertIn("example.com", sql)

if __name__ == "__main__":
    unittest.main(verbosity=2)


