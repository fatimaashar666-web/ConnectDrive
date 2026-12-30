import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";
import Tos from "@/components/tos-page";

export default function TermsOfServicePage() {
  return (
    <main id="top" className="min-h-screen bg-white text-slate-900">
      <Header />
      <Tos />
      <Footer />
    </main>
  );
}
