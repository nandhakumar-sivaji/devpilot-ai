import {
  Bug,
  ClipboardList,
  FlaskConical,
  FolderKanban,
  GitBranch,
  History,
  LayoutDashboard,
  Network,
  ScanSearch,
  Server,
  Settings,
  Sparkles,
  type LucideIcon,
} from "lucide-react";

export type NavItem = { href: string; label: string; icon: LucideIcon };

export const navigation: { heading?: string; items: NavItem[] }[] = [
  {
    items: [
      { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
      { href: "/dashboard/workspace", label: "AI Workspace", icon: Sparkles },
    ],
  },
  {
    heading: "Assistants",
    items: [
      { href: "/dashboard/requirements", label: "Requirements", icon: ClipboardList },
      { href: "/dashboard/architecture", label: "Architecture", icon: Network },
      { href: "/dashboard/code-review", label: "Code Review", icon: ScanSearch },
      { href: "/dashboard/testing", label: "Testing", icon: FlaskConical },
      { href: "/dashboard/bugs", label: "Bug Investigation", icon: Bug },
      { href: "/dashboard/devops", label: "DevOps Assistant", icon: Server },
    ],
  },
  {
    heading: "Workspace",
    items: [
      { href: "/dashboard/projects", label: "Projects", icon: FolderKanban },
      { href: "/dashboard/repositories", label: "Repositories", icon: GitBranch },
      { href: "/dashboard/history", label: "Agent History", icon: History },
      { href: "/dashboard/settings", label: "Settings", icon: Settings },
    ],
  },
];

export const quickActions = [
  { href: "/dashboard/requirements", label: "Analyze Requirements", icon: ClipboardList },
  { href: "/dashboard/code-review", label: "Review Code", icon: ScanSearch },
  { href: "/dashboard/testing", label: "Generate Tests", icon: FlaskConical },
  { href: "/dashboard/bugs", label: "Investigate Bug", icon: Bug },
  { href: "/dashboard/architecture", label: "Design Architecture", icon: Network },
  { href: "/dashboard/devops", label: "Analyze Deployment", icon: Server },
];

export const agentNames: Record<string, string> = {
  requirements: "Requirements Analyst",
  architecture: "Architecture Designer",
  code_review: "Code Reviewer",
  testing: "Testing Engineer",
  bugs: "Bug Investigator",
  devops: "DevOps Assistant",
  coordinator: "AI Workspace",
};
