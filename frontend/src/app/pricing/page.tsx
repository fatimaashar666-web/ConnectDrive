import Pricing from "@/components/home/pricing";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Compare ConnectDrive Free, Growth, Professional, and Enterprise pricing and plan limits.",
};

export default function PricingPage() {
  return <Pricing />;
}
