import { Metadata } from "next/types";
import "./globals.scss";
import { AppShell } from "./shared/components/layout/AppShell/AppShell";

export const metadata: Metadata = {
  title: "Foundry AI",
  description: "Local-first AI workspace",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
