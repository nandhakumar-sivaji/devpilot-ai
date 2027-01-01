import { AnimatedHeading } from "./animated-heading";
import { Bug, ClipboardList, FlaskConical, Network, ScanSearch, Server } from "lucide-react";
import SpotlightCard from "@/components/react-bits/SpotlightCard";

const features = [
  {
    icon: ClipboardList,
    title: "AI Requirements Analyst",
    text: "Convert natural-language requirements into structured user stories, technical specifications, and acceptance criteria.",
  },
  {
    icon: Network,
    title: "AI Architecture Designer",
    text: "Generate architecture recommendations, database schemas, API structures, and Mermaid diagrams.",
  },
  {
    icon: ScanSearch,
    title: "AI Code Reviewer",
    text: "Analyze source code and identify potential bugs, maintainability issues, and security concerns.",
  },
  {
    icon: FlaskConical,
    title: "AI Testing Engineer",
    text: "Generate test scenarios, unit tests, and integration test suggestions.",
  },
  {
    icon: Bug,
    title: "AI Bug Investigator",
    text: "Analyze stack traces, error logs, and bug reports to recommend possible root causes.",
  },
  {
    icon: Server,
    title: "AI DevOps Assistant",
    text: "Analyze CI/CD failures, deployment logs, and infrastructure problems.",
  },
];

// The card takes its colours from the design tokens, so it follows the theme.
const surface = {
  "--spotlight-card-surface": "var(--background)",
  "--spotlight-card-border": "var(--border)",
  "--spotlight-card-shadow": "none",
} as React.CSSProperties;

export function Features() {
  return (
    <section id="features" className="bg-card border-t">
      <div className="container-page py-20 lg:py-28">
        <AnimatedHeading className="max-w-[20ch]" text="Six assistants, one workspace" />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(({ icon: Icon, title, text }) => (
            <SpotlightCard
              key={title}
              spotlightColor="#e3273a"
              intensity={0.5}
              proximity={120}
              className="reveal p-6"
              style={surface}
            >
              <Icon className="text-accent-text size-6" aria-hidden="true" />
              <h3 className="mt-5 text-lg font-semibold">{title}</h3>
              <p className="text-muted-foreground mt-2">{text}</p>
            </SpotlightCard>
          ))}
        </div>
      </div>
    </section>
  );
}
