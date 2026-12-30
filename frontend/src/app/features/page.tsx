import Features from "@/components/home/features";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Features",
  description: "Explore ConnectDrive features for managing contacts, building targeted segments, running campaigns, and tracking email, Web Push, in-app, and SMS engagement.",
};

export default function FeaturesPage() {
  return(
    <main id="top" className="min-h-screen overflow-hidden bg-white text-slate-900">
      <Header />
      <Features />
      <Footer />
    </main>
);
}
