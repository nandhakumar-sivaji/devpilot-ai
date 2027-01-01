import type { Metadata } from "next";
import { DashboardShell } from "@/components/dashboard/shell";
import { SessionProvider } from "@/features/auth/session";

export const metadata: Metadata = { robots: { index: false } };

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <DashboardShell>{children}</DashboardShell>
    </SessionProvider>
  );
}
