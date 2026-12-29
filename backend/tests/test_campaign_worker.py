from datetime import datetime, timezone
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from sqlalchemy import Table
import pytest

from app.models.campaign_run import CampaignRun
from app.models.outbox_event import OutboxEvent
from app.services import campaign_worker_service as worker


class ScalarRows:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


@pytest.mark.asyncio
async def test_enqueue_due_campaign_creates_single_scheduled_run(monkeypatch):
    scheduled_at = datetime(2027, 1, 1, tzinfo=timezone.utc)

    campaign = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        app_id=uuid4(),
        scheduled_at=scheduled_at,
        status="scheduled",
    )

    db = AsyncMock()
    db.add = MagicMock()
    db.execute.return_value = ScalarRows([campaign])
    db.scalar.return_value = None

    count = await worker.enqueue_due_campaigns(
        db,
        datetime(2027, 1, 2, tzinfo=timezone.utc),
    )

    assert count == 1
    assert campaign.status == "running"

    created_run = next(
        call.args[0]
        for call in db.add.call_args_list
        if isinstance(call.args[0], CampaignRun)
    )

    assert created_run.id is not None
    assert created_run.scheduled_for == scheduled_at
    assert created_run.status == "queued"
    created_event = next(
        call.args[0]
        for call in db.add.call_args_list
        if isinstance(call.args[0], OutboxEvent)
    )
    assert created_event.campaign_run_id == created_run.id
    assert created_event.status == "pending"


@pytest.mark.asyncio
async def test_worker_cycle_processes_ready_run(monkeypatch):
    run = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        app_id=uuid4(),
        campaign_id=uuid4(),
        status="queued",
        total_recipients=5,
        recipients_created_at=datetime.now(timezone.utc),
    )

    db = AsyncMock()
    db.execute.return_value = ScalarRows([run])

    monkeypatch.setattr(
        worker,
        "enqueue_due_campaigns",
        AsyncMock(return_value=1),
    )
    monkeypatch.setattr(
        worker,
        "publish_campaign_run_events",
        AsyncMock(return_value={"published": 1, "failed": 0}),
    )

    process = AsyncMock()

    async def refresh_run(instance):
        instance.status = "processing"

    db.refresh.side_effect = refresh_run

    campaign = SimpleNamespace(status="running")
    db.get.return_value = campaign

    monkeypatch.setattr(
        worker,
        "process_campaign_run",
        process,
    )

    result = await worker.run_worker_cycle(db)

    assert result == {
        "scheduled_campaigns": 1,
        "published_outbox_events": 1,
        "failed_outbox_events": 0,
        "processed_runs": 1,
    }

    process.assert_awaited_once_with(
        db=db,
        organization_id=run.organization_id,
        app_id=run.app_id,
        campaign_run_id=run.id,
        batch_size=worker.WORKER_BATCH_SIZE,
    )


@pytest.mark.asyncio
async def test_worker_does_not_process_unready_runs(monkeypatch):
    db = AsyncMock()
    db.execute.return_value = ScalarRows([])

    monkeypatch.setattr(
        worker,
        "enqueue_due_campaigns",
        AsyncMock(return_value=0),
    )
    monkeypatch.setattr(
        worker,
        "publish_campaign_run_events",
        AsyncMock(return_value={"published": 0, "failed": 0}),
    )

    process = AsyncMock()

    monkeypatch.setattr(
        worker,
        "process_campaign_run",
        process,
    )

    result = await worker.run_worker_cycle(db)

    assert result == {
        "scheduled_campaigns": 0,
        "published_outbox_events": 0,
        "failed_outbox_events": 0,
        "processed_runs": 0,
    }

    process.assert_not_awaited()



@pytest.mark.asyncio
async def test_worker_completes_empty_recipient_run(monkeypatch):
    run = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        app_id=uuid4(),
        campaign_id=uuid4(),
        status="queued",
        total_recipients=0,
        recipients_created_at=datetime.now(timezone.utc),
        started_at=None,
        completed_at=None,
    )

    db = AsyncMock()
    db.execute.return_value = ScalarRows([run])

    campaign = SimpleNamespace(status="running")
    db.get.return_value = campaign

    monkeypatch.setattr(
        worker,
        "enqueue_due_campaigns",
        AsyncMock(return_value=0),
    )
    monkeypatch.setattr(
        worker,
        "publish_campaign_run_events",
        AsyncMock(return_value={"published": 0, "failed": 0}),
    )

    process = AsyncMock()
    monkeypatch.setattr(worker, "process_campaign_run", process)

    result = await worker.run_worker_cycle(db)

    assert result["processed_runs"] == 1
    assert run.status == "completed"
    assert run.completed_at is not None
    assert campaign.status == "completed"

    process.assert_not_awaited()


def test_campaign_run_has_database_duplicate_guard_for_schedule():
    table = cast(Table, CampaignRun.__table__)

    constraints = {
        constraint.name
        for constraint in table.constraints
        if constraint.name is not None
    }

    assert "uq_campaign_runs_campaign_scheduled_for" in constraints
