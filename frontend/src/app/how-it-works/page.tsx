import Workflow from "@/components/home/workflow";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "How It Works",
  description: "See how ConnectDrive helps you organize contacts, define your audience, launch campaigns across channels, and measure their performance in one connected workflow.",
};

export default function WorkflowPage() {
  return (
    <main id="top" className="min-h-screen overflow-hidden bg-white text-slate-900">
      <Header />
      <Workflow />
      <Footer />
    </main>
  );
}
