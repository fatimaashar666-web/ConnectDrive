import Header from "@/components/layout/header";
import HeroSection from "@/components/home/hero-section";
import Channels from "@/components/home/channels";
import Features from "@/components/home/features";
import Workflow from "@/components/home/workflow";
import Footer from "@/components/layout/footer";


export default function Home() {

  return (
    <main id="top" className="min-h-screen overflow-hidden bg-white text-slate-900">
      <Header />
      <HeroSection />
      <Channels />
      <Features />
      <Workflow />
      <Footer />
    </main>
  );
}
