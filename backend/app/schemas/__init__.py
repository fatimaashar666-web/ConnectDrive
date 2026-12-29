from app.schemas.segment import (
    SegmentCreate,
    SegmentResponse,
    SegmentRuleCreate,
    SegmentRuleResponse,
)

from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
)

from app.schemas.campaign import (
    CampaignCreate,
    CampaignUpdate,
    CampaignResponse,
)

from app.schemas.campaign_run import CampaignRunResponse

from app.schemas.campaign_recipient import CampaignRecipientResponse

from app.schemas.delivery_attempt import DeliveryAttemptResponse


__all__ = [
    # Segmentation
    "SegmentCreate",
    "SegmentResponse",
    "SegmentRuleCreate",
    "SegmentRuleResponse",

    # Messaging templates
    "TemplateCreate",
    "TemplateUpdate",
    "TemplateResponse",

    # Campaign management
    "CampaignCreate",
    "CampaignUpdate",
    "CampaignResponse",

    # Campaign execution
    "CampaignRunResponse",
    "CampaignRecipientResponse",
    "DeliveryAttemptResponse",
]