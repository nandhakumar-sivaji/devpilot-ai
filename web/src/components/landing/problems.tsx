import { AnimatedHeading } from "./animated-heading";
const problems = [
  [
    "Unclear software requirements",
    "Turn a rough request into user stories and acceptance criteria you can agree on.",
  ],
  [
    "Time-consuming architecture planning",
    "Start from a proposed structure, data model and diagram, then adjust it.",
  ],
  [
    "Manual code reviews",
    "Get a first pass with severity and line references before a teammate looks.",
  ],
  ["Repetitive test creation", "Draft unit, integration and edge-case tests from the code itself."],
  [
    "Difficult bug investigations",
    "Work from a stack trace to likely causes and the next thing to check.",
  ],
  [
    "Complicated deployment troubleshooting",
    "Read failing pipeline and server logs with an explanation beside them.",
  ],
];

export function Problems() {
  return (
    <section id="product" className="border-t">
      <div className="container-page grid gap-12 py-20 lg:grid-cols-[1fr_1.6fr] lg:py-28">
        <div className="lg:sticky lg:top-28 lg:self-start">
          <AnimatedHeading text="Less time on the work around the code" />
          <p className="text-muted-foreground mt-5 max-w-md">
            DevPilot AI is for developers and small teams who write software and also plan it,
            review it, test it and keep it running.
          </p>
        </div>
        <dl className="divide-y border-y">
          {problems.map(([problem, answer]) => (
            <div key={problem} className="grid gap-1 py-5 sm:grid-cols-2 sm:gap-8">
              <dt className="font-semibold">{problem}</dt>
              <dd className="text-muted-foreground">{answer}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
