import type { Metadata } from "next";
import { WorkspaceChat } from "@/features/workspace/chat";

export const metadata: Metadata = { title: "AI Workspace" };

export default function Page() {
  return <WorkspaceChat />;
}
