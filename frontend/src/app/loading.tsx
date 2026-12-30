import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";

function Skeleton({ className = "" }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`animate-pulse rounded-xl bg-slate-800/80 ${className}`}
    />
  );
}

export default function Loading() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Header />

      <main
        aria-busy="true"
        aria-label="Loading ConnectDrive"
        className="overflow-hidden"
      >
        <p role="status" className="sr-only">
          Loading page content…
        </p>

        <section className="mx-auto grid min-h-[560px] max-w-7xl items-center gap-14 px-5 py-20 lg:grid-cols-2 lg:px-8">
          <div className="space-y-6">
            <Skeleton className="h-8 w-44 rounded-full" />
            <div className="space-y-3">
              <Skeleton className="h-12 w-full max-w-xl" />
              <Skeleton className="h-12 w-5/6 max-w-lg" />
            </div>
            <Skeleton className="h-5 w-full max-w-lg" />
            <Skeleton className="h-5 w-4/5 max-w-md" />
            <div className="flex gap-3 pt-3">
              <Skeleton className="h-12 w-36 rounded-lg" />
              <Skeleton className="h-12 w-32 rounded-lg" />
            </div>
          </div>

          <div className="rounded-3xl border border-slate-800 bg-slate-900 p-5 shadow-xl shadow-black/20 sm:p-8">
            <div className="flex items-center justify-between border-b border-slate-800 pb-5">
              <div className="space-y-2">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-3 w-48" />
              </div>
              <Skeleton className="h-9 w-9 rounded-full" />
            </div>
            <div className="grid gap-4 py-6 sm:grid-cols-3">
              {[0, 1, 2].map((item) => (
                <div
                  key={item}
                  className="rounded-2xl border border-slate-800 bg-slate-950 p-4"
                >
                  <Skeleton className="h-3 w-20" />
                  <Skeleton className="mt-4 h-7 w-24" />
                  <Skeleton className="mt-3 h-3 w-16" />
                </div>
              ))}
            </div>
            <Skeleton className="h-48 w-full rounded-2xl" />
          </div>
        </section>

        <section
          aria-hidden="true"
          className="border-y border-slate-800 bg-slate-900/50 py-14"
        >
          <div className="mx-auto max-w-7xl px-5 lg:px-8">
            <Skeleton className="mx-auto h-4 w-48" />
            <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
              {[0, 1, 2, 3, 4, 5].map((item) => (
                <Skeleton key={item} className="h-14 rounded-xl" />
              ))}
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
