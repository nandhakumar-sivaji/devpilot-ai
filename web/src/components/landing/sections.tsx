import { AnimatedHeading } from "./animated-heading";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { TechLoop } from "./tech-loop";

const steps = [
  ["Describe", "Developers describe a requirement, issue, or engineering problem."],
  ["Analyze", "AI agents understand the request and gather relevant project context."],
  ["Generate", "The system generates plans, recommendations, code suggestions, or test cases."],
  [
    "Review",
    "Developers review the result, edit it and decide what to use. Nothing runs on its own.",
  ],
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-t">
      <div className="container-page py-20 lg:py-28">
        <AnimatedHeading text="How it works" />
        <ol className="mt-12 grid gap-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-8">
          {steps.map(([title, text], index) => (
            <li key={title} className="reveal border-primary border-t-2 pt-5">
              <span className="font-dot text-accent-text text-4xl font-black" aria-hidden="true">
                {index + 1}
              </span>
              <h3 className="mt-3 text-lg font-semibold">{title}</h3>
              <p className="text-muted-foreground mt-2">{text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

const technology: [string, string][] = [
  ["Next.js", "Website and dashboard"],
  ["TypeScript", "Typed interface code"],
  ["Python", "Service language"],
  ["FastAPI", "REST API"],
  ["PostgreSQL", "Application data"],
  ["LangGraph", "Agent workflows"],
  ["OpenAI", "Language models"],
  ["Tree-sitter", "Source code parsing"],
  ["MCP", "Developer tool access"],
  ["Docker", "Container setup"],
];

export function Technology() {
  return (
    <section id="technology" className="bg-card border-t py-20 lg:py-28">
      <AnimatedHeading className="container-page mb-14" text="Built on tools you know" />
      <TechLoop items={technology} />
    </section>
  );
}

const security = [
  [
    "Secure authentication",
    "Passwords are hashed with Argon2. Sessions live in cookies that page scripts cannot read, and you can end them at any time.",
  ],
  [
    "Controlled repository access",
    "Repository access is read-only, and limited to repositories you add to your workspace.",
  ],
  ["Human approval", "Results are suggestions. You edit, save or discard them."],
  [
    "No code execution",
    "DevPilot AI reads the code you submit. It never runs it and never changes your infrastructure.",
  ],
  [
    "Secret protection",
    "Common key and password patterns are removed from your input before it reaches a language model.",
  ],
  ["Separate workspaces", "Every request is checked against your workspace and your role in it."],
];

export function Security() {
  return (
    <section id="security" className="border-t">
      <div className="container-page grid gap-12 py-20 lg:grid-cols-[1fr_1.6fr] lg:py-28">
        <div>
          <AnimatedHeading text="You stay in control" />
          <p className="text-muted-foreground mt-5 max-w-md">
            An AI review can miss problems. Treat every result as advice from a colleague, and keep
            your own checks in place.
          </p>
        </div>
        <dl className="grid gap-x-10 gap-y-8 sm:grid-cols-2">
          {security.map(([title, text]) => (
            <div key={title}>
              <dt className="font-semibold">{title}</dt>
              <dd className="text-muted-foreground mt-1.5">{text}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}

export function FinalCta() {
  return (
    <section className="bg-band text-white">
      <div className="container-page py-20 lg:py-24">
        <AnimatedHeading
          className="max-w-[24ch]"
          text="Make Your Software Development Workflow Smarter."
        />
        <p className="mt-5 max-w-2xl text-lg">
          Bring requirements, architecture, code review, testing, and AI-powered engineering
          assistance into one workspace.
        </p>
        <div className="mt-9 flex flex-wrap gap-3">
          <Button asChild size="lg" className="bg-white text-black hover:bg-white/85">
            <Link href="/register">Start Building</Link>
          </Button>
          <Button asChild size="lg" variant="outline" className="border-white hover:bg-white/15">
            <Link href="/login">Sign In</Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
