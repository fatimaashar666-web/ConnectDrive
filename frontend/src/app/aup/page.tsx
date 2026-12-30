import Aup from "@/components/aup-page";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Acceptable Use Policy",
  description: "Read the rules and requirements for responsible use of ConnectDrive messaging and engagement services.",
};

export default function AupPage() {
  return (
    <>
      <Aup />
    </>
  );
}
