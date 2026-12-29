from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class OrganizationMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    email: str
    full_name: str
    role: str
    status: str
    joined_at: datetime | None
    created_at: datetime


class OrganizationMemberRoleUpdate(BaseModel):
    role: Literal["admin", "member"]


class OrganizationMemberActionResponse(BaseModel):
    message: str