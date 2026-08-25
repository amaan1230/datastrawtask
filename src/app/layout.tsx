import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Datastraw CX Reply Assistant - AI-Powered Customer Support",
  description: "Generate AI-assisted brand compliant responses for customer conversations with built-in guardrails and auditing.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
