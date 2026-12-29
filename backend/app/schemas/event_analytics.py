from datetime import date
from pydantic import BaseModel, ConfigDict


class EventNameCount(BaseModel):
    name: str
    count: int


class EventDailyCount(BaseModel):
    date: date
    count: int


class EventSourceCount(BaseModel):
    source: str
    count: int


class EventAnalyticsResponse(BaseModel):
    total_events: int
    unique_event_names: int
    unique_contacts: int
    event_counts: list[EventNameCount]
    daily_counts: list[EventDailyCount]
    source_counts: list[EventSourceCount]

    model_config = ConfigDict(from_attributes=True)
