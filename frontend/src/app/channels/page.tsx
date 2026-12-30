import Channels from "@/components/home/channels";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Channels",
  description: "Explore ConnectDrive’s four messaging channels: email, Web Push, SMS, and in-app messaging.",
};

export default function ChannelsPage() {
  return(
    <main id="top" className="min-h-screen overflow-hidden bg-white text-slate-900">
      <Header />
      <Channels />
      <Footer />
    </main>
);
}
