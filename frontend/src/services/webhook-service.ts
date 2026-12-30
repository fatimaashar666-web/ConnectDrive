import type { ResendWebhookIntegration } from "@/types/dashboard";

/** Resend is the only inbound webhook consumer currently implemented by the backend. */
export function getResendWebhookIntegration(): ResendWebhookIntegration {
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "";
  return {
    endpoint: `${apiBaseUrl}/webhooks/resend`,
    method: "POST",
    provider: "Resend",
    signatureHeader: "svix-signature",
    configuredByEnvironment: "RESEND_WEBHOOK_SECRET",
  };
}
