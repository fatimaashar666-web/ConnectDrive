export type UUID = string;

export type Channel = "email" | "push" | "sms" | "in_app";

export type WorkspaceParams = {
  organization_id: UUID;
  app_id: UUID;
};

export type ListParams = WorkspaceParams & {
  limit?: number;
  offset?: number;
};

export type WorkspaceScope = WorkspaceParams;
export interface AppRecord {
  id: UUID;
  organization_id: UUID;
  created_by_user_id: UUID;
  name: string;
  slug: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AppCreate {
  organization_id: UUID;
  name: string;
  slug: string;
  description?: string | null;
}

export interface AppUpdate {
  name?: string;
  slug?: string;
  description?: string | null;
}

export interface OrganizationRecord {
  id: UUID;
  name: string;
  slug: string;
  created_by_user_id: UUID;
  status: string;
  role: string;
  created_at: string;
  updated_at: string;
}

export interface OrganizationCreate {
  name: string;
  slug?: string | null;
}

export interface OrganizationUpdate {
  name?: string;
  slug?: string;
}

export interface CampaignRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  description: string | null;
  channel: Channel;
  template_id: UUID | null;
  segment_id: UUID | null;
  status: string;
  scheduled_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CampaignCreate {
  name: string;
  description?: string | null;
  channel: Channel;
  template_id?: UUID | null;
  segment_id?: UUID | null;
  scheduled_at?: string | null;
}

export interface CampaignUpdate {
  name?: string;
  description?: string | null;
  template_id?: UUID | null;
  segment_id?: UUID | null;
  scheduled_at?: string | null;
  status?: string;
}

export interface CampaignAnalytics {
  campaign_id: UUID;
  campaign_name: string;
  total_runs: number;
  total_recipients: number;
  processed_count: number;
  pending_count: number;
  queued_count: number;
  sending_count: number;
  sent_count: number;
  delivered_count: number;
  failed_count: number;
  skipped_count: number;
  delivery_rate: number;
  failure_rate: number;
  runs: Array<{
    campaign_run_id: UUID;
    status: string;
    total_recipients: number;
    pending_count: number;
    queued_count: number;
    sending_count: number;
    sent_count: number;
    delivered_count: number;
    failed_count: number;
    skipped_count: number;
    created_at: string;
  }>;
}

export interface CampaignRunRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  campaign_id: UUID;
  status: "queued" | "processing" | "completed" | "failed" | "cancelled";
  total_recipients: number;
  processed_recipients: number;
  sent_count: number;
  delivered_count: number;
  failed_count: number;
  skipped_count: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CampaignRecipientPreparation {
  campaign_run_id: UUID;
  created_recipients: number;
  message: string;
}

export interface CampaignBatchResult {
  campaign_run_id: UUID;
  batch_size: number;
  processed_in_batch: number;
  sent: number;
  skipped: number;
  failed: number;
  remaining_pending: number;
  due_pending: number;
  recovered_for_retry: number;
  marked_unknown: number;
  message: string;
}

export interface ContactRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  external_id: string | null;
  first_name: string | null;
  last_name: string | null;
  full_name: string | null;
  custom_attributes: Record<string, unknown>;
  status: "active" | "archived";
  created_at: string;
  updated_at: string;
}

export interface ContactCreate {
  external_id?: string | null;
  first_name?: string | null;
  last_name?: string | null;
  full_name?: string | null;
  custom_attributes?: Record<string, unknown>;
}

export interface ContactUpdate {
  first_name?: string | null;
  last_name?: string | null;
  full_name?: string | null;
  custom_attributes?: Record<string, unknown>;
}

export interface SubscriptionRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  contact_id: UUID;
  channel: Channel;
  status: "subscribed" | "unsubscribed";
  consent_source: string | null;
  consent_at: string | null;
  unsubscribed_at: string | null;
  subscription_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface SubscriptionCreate {
  channel: Channel;
  status: "subscribed" | "unsubscribed";
  consent_source?: string | null;
  subscription_metadata?: Record<string, unknown>;
}

export interface ContactIdentityCreate {
  channel: "email" | "phone" | "web_push" | "external";
  identifier: string;
  is_primary?: boolean;
  identity_metadata?: Record<string, unknown>;
}

export interface ContactIdentityRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  contact_id: UUID;
  channel: "email" | "phone" | "web_push" | "external";
  identifier: string;
  normalized_identifier: string;
  is_primary: boolean;
  is_verified: boolean;
  identity_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ContactImportResult {
  total_rows: number;
  imported: number;
  skipped_duplicates: number;
  failed: number;
  errors: Array<{ row: number; error: unknown }>;
}

export interface SegmentRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  description: string | null;
  segment_type: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface SegmentCreate {
  name: string;
  description?: string | null;
  segment_type?: "dynamic";
}

export interface SegmentRuleRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  segment_id: UUID;
  field: string;
  operator: string;
  value: Record<string, unknown>;
  logical_group: number;
  position: number;
  created_at: string;
}

export interface SegmentRuleCreate {
  field: string;
  operator: string;
  value: Record<string, unknown>;
  logical_group?: number;
  position?: number;
}

export interface TagRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  description: string | null;
  color: string | null;
  created_at: string;
}

export interface ContactTagRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  contact_id: UUID;
  tag_id: UUID;
  created_at: string;
}

export interface TagCreate {
  name: string;
  description?: string | null;
  color?: string | null;
}

export interface TagUpdate {
  name?: string;
  description?: string | null;
  color?: string | null;
}

export interface TemplateRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  description: string | null;
  channel: Channel;
  subject: string | null;
  content: Record<string, unknown>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface TemplateCreate {
  name: string;
  description?: string | null;
  channel: Channel;
  subject?: string | null;
  content: Record<string, unknown>;
}

export interface TemplateUpdate {
  name?: string;
  description?: string | null;
  subject?: string | null;
  content?: Record<string, unknown>;
  status?: string;
}

export interface EventRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  contact_id: UUID | null;
  contact_full_name?: string | null;
  event_definition_id: UUID | null;
  name: string;
  properties: Record<string, unknown>;
  source: string;
  idempotency_key: string | null;
  occurred_at: string;
  received_at: string;
}

export interface EventCreate {
  contact_id?: UUID | null;
  event_definition_id?: UUID | null;
  name: string;
  properties?: Record<string, unknown>;
  source?: "sdk" | "api" | "import" | "system";
  idempotency_key?: string | null;
  occurred_at?: string;
}

export interface EventDefinitionRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  description: string | null;
  properties_schema: Record<string, unknown>;
  status: "active" | "archived";
  created_by_user_id: UUID | null;
  created_at: string;
  updated_at: string;
}

export interface EventDefinitionCreate {
  name: string;
  description?: string | null;
  properties_schema: Record<string, unknown>;
}

export interface EventDefinitionUpdate {
  name?: string;
  description?: string | null;
  properties_schema?: Record<string, unknown>;
}

export interface EventAnalytics {
  total_events: number;
  unique_event_names: number;
  unique_contacts: number;
  event_counts: Array<{ name: string; count: number }>;
  daily_counts: Array<{ date: string; count: number }>;
  source_counts: Array<{ source: string; count: number }>;
}

export interface ApiKeyRecord {
  id: UUID;
  organization_id: UUID;
  app_id: UUID;
  name: string;
  key_prefix: string;
  key_type: "public" | "secret";
  status: "active" | "revoked";
  last_used_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  created_at: string;
}

export interface CreatedApiKey extends ApiKeyRecord {
  api_key: string;
}

export interface OrganizationMemberRecord {
  id: UUID;
  user_id: UUID;
  email: string;
  full_name: string;
  role: string;
  status: string;
  joined_at: string | null;
  created_at: string;
}

export interface OrganizationInviteRecord {
  id: UUID;
  organization_id: UUID;
  email: string;
  role: string;
  status: string;
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
  invitation_token?: string;
}

export interface ResendWebhookIntegration {
  endpoint: string;
  method: "POST";
  provider: "Resend";
  signatureHeader: "svix-signature";
  configuredByEnvironment: "RESEND_WEBHOOK_SECRET";
}
