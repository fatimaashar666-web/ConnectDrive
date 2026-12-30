import type { ReactNode } from "react";

type DashboardContentProps = { children: ReactNode };

export default function DashboardContent({ children }: DashboardContentProps) {
  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-7 sm:px-6 sm:py-9 lg:px-8">
      {children}
    </div>
  );
}
