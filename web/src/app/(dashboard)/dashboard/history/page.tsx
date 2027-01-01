import type { Metadata } from "next";
import { HistoryPage } from "@/features/history/history";

export const metadata: Metadata = { title: "Agent History" };

export default function Page() {
  return <HistoryPage />;
}
