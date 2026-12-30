import SessionHandler from "@/components/auth/session-handler";
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "ConnectDrive | Customer Engagement Platform",
    template: "%s | ConnectDrive",
  },
  description:
    "ConnectDrive helps businesses engage customers through email, Web Push, in-app messaging, and SMS.",
};

export default function RootLayout({
  children,
}: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className="h-full antialiased dark">
      <body className="min-h-full flex flex-col">
        <SessionHandler />
        {children}
      </body>
    </html>
  );
}
