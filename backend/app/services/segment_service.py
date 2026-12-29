from datetime import date, datetime, time, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.models.segment import Segment
from app.models.segment_rule import SegmentRule
from app.models.subscription import Subscription
from app.services.segment_validator import validate_segment_rule


# Extract the actual value stored in the JSONB column.
def extract_rule_value(rule_value: dict) -> Any:
    if not isinstance(rule_value, dict):
        raise ValueError("Rule value must be a JSON object.")

    if "value" not in rule_value:
        raise ValueError("Rule value must contain a 'value' key.")

    return rule_value["value"]


# Convert ISO date strings into timezone-aware datetimes.
def parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        result = value
    elif isinstance(value, date):
        result = datetime.combine(value, time.min)
    elif isinstance(value, str):
        try:
            result = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValueError("Invalid ISO date or datetime.") from exc
    else:
        raise ValueError("Invalid date value.")

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result


# Build a SQLAlchemy condition for a database column.
def build_condition(column, operator: str, value: Any):

    if operator == "equals":
        return column == value

    if operator == "not_equals":
        return column != value

    if operator == "contains":
        return column.ilike(f"%{value}%")

    if operator == "not_contains":
        return ~column.ilike(f"%{value}%")

    if operator == "in":
        return column.in_(value)

    if operator == "not_in":
        return column.not_in(value)

    if operator == "greater_than":
        return column > value

    if operator == "less_than":
        return column < value

    if operator == "between":
        return column.between(value[0], value[1])

    if operator == "exists":
        return column.is_not(None)

    if operator == "not_exists":
        return column.is_(None)

    raise ValueError(f"Unsupported operator: {operator}")


# Build a correlated EXISTS condition for identities.

def build_identity_condition(channel, operator, value):
    identity_query = select(ContactIdentity.id).where(
        ContactIdentity.organization_id == Contact.organization_id,
        ContactIdentity.app_id == Contact.app_id,
        ContactIdentity.contact_id == Contact.id,
        ContactIdentity.channel == channel,
    )

    if operator in {"exists", "not_exists"}:
        exists_condition = identity_query.exists()
        return ~exists_condition if operator == "not_exists" else exists_condition

    if operator in {"not_equals", "not_contains", "not_in"}:
        positive_operator = {
            "not_equals": "equals",
            "not_contains": "contains",
            "not_in": "in",
        }[operator]

        identity_query = identity_query.where(
            build_condition(
                ContactIdentity.normalized_identifier,
                positive_operator,
                value,
            )
        )

        return ~identity_query.exists()

    identity_query = identity_query.where(
        build_condition(
            ContactIdentity.normalized_identifier,
            operator,
            value,
        )
    )

    return identity_query.exists()


# Build a correlated EXISTS condition for subscriptions.
def build_subscription_condition(
    channel: str,
    operator: str,
    value: Any,
):
    subscription_query = select(Subscription.id).where(
        Subscription.organization_id == Contact.organization_id,
        Subscription.app_id == Contact.app_id,
        Subscription.contact_id == Contact.id,
        Subscription.channel == channel,
    )

    if operator not in {"exists", "not_exists"}:
        subscription_query = subscription_query.where(
            build_condition(
                Subscription.status,
                operator,
                value,
            )
        )

    exists_condition = subscription_query.exists()

    return (
        ~exists_condition
        if operator == "not_exists"
        else exists_condition
    )


# Convert one saved segment rule into a SQLAlchemy condition.
def build_rule_condition(rule: SegmentRule):

    value = extract_rule_value(rule.value)

    validate_segment_rule(
        field=rule.field,
        operator=rule.operator,
        value=value,
    )

    field = rule.field
    operator = rule.operator

    if operator == "between":
        value = [
            parse_datetime(item)
            for item in value
        ]
    elif field == "contact.created_at" and operator not in {
        "exists",
        "not_exists",
        "in",
        "not_in",
    }:
        if operator in {"equals", "not_equals", "greater_than", "less_than"}:
            value = parse_datetime(value)

    # Direct contact fields.
    contact_fields = {
        "contact.first_name": Contact.first_name,
        "contact.last_name": Contact.last_name,
        "contact.external_id": Contact.external_id,
        "contact.status": Contact.status,
        "contact.created_at": Contact.created_at,
    }

    if field in contact_fields:
        return build_condition(
            contact_fields[field],
            operator,
            value,
        )

    # Custom contact attributes.
    if field.startswith("contact.custom_attributes."):
        attribute_name = field.removeprefix(
            "contact.custom_attributes."
        )

        if not attribute_name or "." in attribute_name:
            raise ValueError("Invalid custom attribute field.")

        if operator == "exists":
            return Contact.custom_attributes.has_key(attribute_name)

        if operator == "not_exists":
            return ~Contact.custom_attributes.has_key(attribute_name)

        attribute_column = Contact.custom_attributes[
            attribute_name
        ].astext

        return build_condition(
            attribute_column,
            operator,
            value,
        )

    # Contact identities.
    if field == "identity.email":
        return build_identity_condition(
            "email",
            operator,
            value,
        )

    if field == "identity.phone":
        return build_identity_condition(
            "phone",
            operator,
            value,
        )

    # Subscription channels.
    subscription_fields = {
        "subscription.email.status": "email",
        "subscription.push.status": "push",
        "subscription.sms.status": "sms",
    }

    if field in subscription_fields:
        return build_subscription_condition(
            subscription_fields[field],
            operator,
            value,
        )

    raise ValueError(f"Unsupported segment field: {field}")


# Combine rules: AND within each group, OR between groups.
def build_segment_conditions(rules: list[SegmentRule]):

    if not rules:
        raise ValueError("A segment must have at least one rule.")

    grouped_conditions = {}

    for rule in rules:
        if rule.logical_group < 0:
            raise ValueError("Logical group cannot be negative.")

        condition = build_rule_condition(rule)

        grouped_conditions.setdefault(
            rule.logical_group,
            [],
        ).append(condition)

    group_conditions = [
        and_(*conditions)
        for conditions in grouped_conditions.values()
    ]

    return or_(*group_conditions)


# Load the segment and its rules securely.
async def get_segment_conditions(
    session: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    segment_id: UUID,
):
    segment_query = select(Segment).where(
        Segment.id == segment_id,
        Segment.organization_id == organization_id,
        Segment.app_id == app_id,
        Segment.status == "active",
        Segment.segment_type == "dynamic",
    )

    segment = await session.scalar(segment_query)

    if segment is None:
        raise ValueError("Active dynamic segment not found.")

    rules_query = (
        select(SegmentRule)
        .where(
            SegmentRule.segment_id == segment_id,
            SegmentRule.organization_id == organization_id,
            SegmentRule.app_id == app_id,
        )
        .order_by(
            SegmentRule.logical_group,
            SegmentRule.position,
        )
    )

    rules_result = await session.scalars(rules_query)
    rules = list(rules_result)

    return build_segment_conditions(rules)


# Return matching contacts.
async def get_segment_contacts(
    session: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    segment_id: UUID,
    limit: int = 50,
    offset: int = 0,
):
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    conditions = await get_segment_conditions(
        session,
        organization_id,
        app_id,
        segment_id,
    )

    query = (
        select(Contact)
        .where(
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
            conditions,
        )
        .order_by(Contact.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await session.scalars(query)

    return list(result.all())


# Count matching contacts.
async def count_segment_contacts(
    session: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    segment_id: UUID,
):
    conditions = await get_segment_conditions(
        session,
        organization_id,
        app_id,
        segment_id,
    )

    query = select(func.count(Contact.id)).where(
        Contact.organization_id == organization_id,
        Contact.app_id == app_id,
        conditions,
    )

    return await session.scalar(query)
