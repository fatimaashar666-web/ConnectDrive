import Link from "next/link";
import { Command } from "lucide-react";

type LogoProps = {
  variant?: "default" | "inverse";
};

export default function Logo({ variant = "default" }: LogoProps) {
  return (
    <Link href="/" className="flex items-center gap-2.5">
      <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white shadow-lg shadow-blue-600/20">
        <Command size={21} strokeWidth={2.5} />
      </div>

      <span className={`text-[21px] font-bold tracking-tight ${variant === "inverse" ? "text-white" : "text-slate-950"}`}>
        Connect<span className="text-violet-700"> Drive</span>
      </span>
    </Link>
  );
}
