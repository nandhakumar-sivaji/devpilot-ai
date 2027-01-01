"use client";

import { Badge } from "@/components/ui/card";
import type {
  ArchitectureResult,
  Artifact,
  BugsResult,
  CodeReviewResult,
  DevopsResult,
  RequirementsResult,
  TestingResult,
} from "@/types/agents";
import { Diagram } from "./diagram";
import { Bullets, CodeBlock, Row, Rows, Section, SeverityBadge, words } from "./result-parts";

const quiet = "text-muted-foreground";

function Reasons({ title, items }: { title: string; items: { title: string; reason: string }[] }) {
  return (
    <Section title={title} empty={!items.length}>
      <Rows>
        {items.map((r, i) => (
          <Row key={i} title={r.title}>
            <p className={quiet}>{r.reason}</p>
          </Row>
        ))}
      </Rows>
    </Section>
  );
}

export function RequirementsView({ result: r }: { result: RequirementsResult }) {
  return (
    <>
      <Section title="Functional requirements" empty={!r.functional_requirements.length}>
        <Rows>
          {r.functional_requirements.map((f, i) => (
            <Row key={i} title={f.title} badge={<Badge>{words(f.priority)}</Badge>}>
              <p className={quiet}>{f.description}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Non-functional requirements" empty={!r.non_functional_requirements.length}>
        <Rows>
          {r.non_functional_requirements.map((f, i) => (
            <Row key={i} title={f.category}>
              <p className={quiet}>{f.description}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="User stories" empty={!r.user_stories.length}>
        <Rows>
          {r.user_stories.map((s, i) => (
            <Row key={i} title={`As a ${s.role}, I want to ${s.goal}`}>
              <p className={quiet}>So that {s.benefit}</p>
              <ul className="marker:text-accent-text list-disc space-y-1 pl-5 text-sm">
                {s.acceptance_criteria.map((c, j) => (
                  <li key={j}>{c}</li>
                ))}
              </ul>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Acceptance criteria" empty={!r.acceptance_criteria.length}>
        <Bullets items={r.acceptance_criteria} />
      </Section>
      <Reasons title="Technical recommendations" items={r.technical_recommendations} />
      <Section title="Development tasks" empty={!r.development_tasks.length}>
        <Rows>
          {r.development_tasks.map((t, i) => (
            <Row key={i} title={t.title} badge={<Badge>{words(t.size)}</Badge>}>
              <p className={quiet}>{t.description}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Open questions" empty={!r.open_questions.length}>
        <Bullets items={r.open_questions} />
      </Section>
    </>
  );
}

export function ArchitectureView({ item }: { item: Artifact<ArchitectureResult> }) {
  const { result: r, diagrams } = item;
  return (
    <>
      <Section title="Recommended architecture">
        <div className="space-y-2 p-5">
          <p className="font-semibold">{r.recommended_architecture}</p>
          <p className={quiet}>{r.reasoning}</p>
        </div>
      </Section>
      {diagrams.architecture && (
        <Section title="Architecture diagram">
          <Diagram source={diagrams.architecture} label="Architecture diagram" />
        </Section>
      )}
      <Section title="Components" empty={!r.components.length}>
        <Rows>
          {r.components.map((c, i) => (
            <Row key={i} title={c.name} badge={<Badge>{words(c.kind)}</Badge>}>
              <p className={quiet}>{c.responsibility}</p>
              <p className="text-sm">{c.technology}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="API endpoints" empty={!r.api_endpoints.length}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className={quiet}>
              <tr className="border-b">
                <th className="px-5 py-3 font-medium">Method</th>
                <th className="px-5 py-3 font-medium">Path</th>
                <th className="px-5 py-3 font-medium">Purpose</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {r.api_endpoints.map((e, i) => (
                <tr key={i}>
                  <td className="px-5 py-3 font-mono text-xs">{e.method}</td>
                  <td className="px-5 py-3 font-mono text-xs">{e.path}</td>
                  <td className="px-5 py-3">{e.purpose}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>
      {diagrams.database && (
        <Section title="Database diagram">
          <Diagram source={diagrams.database} label="Database diagram" />
        </Section>
      )}
      <Section title="Database entities" empty={!r.database_entities.length}>
        <Rows>
          {r.database_entities.map((e, i) => (
            <Row key={i} title={e.name}>
              <p className={quiet}>{e.purpose}</p>
              <ul className="flex flex-wrap gap-2">
                {e.fields.map((f, j) => (
                  <li key={j} className="rounded-md border px-2 py-0.5 font-mono text-xs">
                    {f.name}: {f.type}
                    {f.key !== "none" && ` (${f.key} key)`}
                  </li>
                ))}
              </ul>
            </Row>
          ))}
        </Rows>
      </Section>
      <Reasons title="Technology recommendations" items={r.technology_recommendations} />
      <Section title="Development phases" empty={!r.development_phases.length}>
        <Rows>
          {r.development_phases.map((p, i) => (
            <Row key={i} title={`${i + 1}. ${p.name}`}>
              <ul className="marker:text-accent-text list-disc space-y-1 pl-5">
                {p.goals.map((g, j) => (
                  <li key={j}>{g}</li>
                ))}
              </ul>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Risks" empty={!r.risks.length}>
        <Bullets items={r.risks} />
      </Section>
    </>
  );
}

function place(f: CodeReviewResult["findings"][number]): string {
  if (f.start_line === null) return f.file;
  const end = f.end_line && f.end_line !== f.start_line ? `-${f.end_line}` : "";
  return `${f.file}, line ${f.start_line}${end}`;
}

export function CodeReviewView({ item }: { item: Artifact<CodeReviewResult> }) {
  const { result: r } = item;
  const pasted = typeof item.input.code === "string" ? item.input.code.split("\n") : [];
  return (
    <>
      <Section title={`Findings (${r.findings.length})`}>
        {r.findings.length === 0 ? (
          <p className="p-5">
            The review reported no findings. This does not show that the code is secure or correct.
          </p>
        ) : (
          <Rows>
            {r.findings.map((f, i) => (
              <Row key={i} title={f.title} badge={<SeverityBadge severity={f.severity} />}>
                <p className="text-muted-foreground text-sm">
                  <span className="font-mono">{place(f)}</span>, {f.category}
                </p>
                {pasted.length > 0 && f.start_line !== null && (
                  <pre
                    tabIndex={0}
                    aria-label={`Source of ${f.title}`}
                    className="bg-muted border-primary overflow-x-auto border-l-2 px-3 py-2 text-[13px]"
                  >
                    {pasted
                      .slice(
                        f.start_line - 1,
                        Math.min(f.end_line ?? f.start_line, f.start_line + 11),
                      )
                      .map((line, n) => `${(f.start_line ?? 1) + n}  ${line}`)
                      .join("\n")}
                  </pre>
                )}
                <p>{f.explanation}</p>
                <p>
                  <span className="font-medium">Improvement: </span>
                  {f.recommendation}
                </p>
                {f.suggested_patch && (
                  <CodeBlock code={f.suggested_patch} label="Suggested replacement" />
                )}
              </Row>
            ))}
          </Rows>
        )}
      </Section>
      <Section title="Not checked" empty={!r.not_checked.length}>
        <Bullets items={r.not_checked} />
      </Section>
    </>
  );
}

export function TestingView({ result: r }: { result: TestingResult }) {
  return (
    <>
      <Section title="Test cases" empty={!r.test_cases.length}>
        <Rows>
          {r.test_cases.map((t, i) => (
            <Row key={i} title={t.name} badge={<Badge>{words(t.kind)}</Badge>}>
              <p className={quiet}>{t.scenario}</p>
              <p>
                <span className="font-medium">Expected: </span>
                {t.expected}
              </p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title={`Test file (${r.framework})`} empty={!r.test_code}>
        <div className="p-5">
          <CodeBlock code={r.test_code} label={r.test_filename || "Test file"} />
        </div>
      </Section>
      <Section title="Assumptions" empty={!r.assumptions.length}>
        <Bullets items={r.assumptions} />
      </Section>
    </>
  );
}

export function BugsView({ result: r }: { result: BugsResult }) {
  return (
    <>
      <Section title="Possible root causes" empty={!r.root_causes.length}>
        <Rows>
          {r.root_causes.map((c, i) => (
            <Row
              key={i}
              title={c.cause}
              badge={
                <Badge tone={c.likelihood === "high" ? "red" : "neutral"}>
                  {words(c.likelihood)} likelihood
                </Badge>
              }
            >
              <p className={quiet}>Evidence: {c.evidence}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Relevant files" empty={!r.relevant_files.length}>
        <Rows>
          {r.relevant_files.map((f, i) => (
            <Row key={i} title={f.line ? `${f.file}, line ${f.line}` : f.file}>
              <p className={quiet}>{f.reason}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Debugging steps" empty={!r.debugging_steps.length}>
        <Bullets items={r.debugging_steps} ordered />
      </Section>
      <Section title="Proposed fix">
        <div className="space-y-4 p-5">
          <p>{r.proposed_fix}</p>
          {r.fix_code && <CodeBlock code={r.fix_code} label="Proposed code" />}
        </div>
      </Section>
      <Section title="Regression tests" empty={!r.regression_tests.length}>
        <Rows>
          {r.regression_tests.map((t, i) => (
            <Row key={i} title={t.name}>
              <p className={quiet}>{t.scenario}</p>
            </Row>
          ))}
        </Rows>
      </Section>
    </>
  );
}

const risks: Record<string, { label: string; tone: "green" | "amber" | "red" }> = {
  read_only: { label: "Only reads", tone: "green" },
  changes_configuration: { label: "Changes configuration", tone: "amber" },
  can_cause_downtime: { label: "Can cause downtime", tone: "red" },
};

export function DevopsView({ result: r }: { result: DevopsResult }) {
  return (
    <>
      <Section title="Problems" empty={!r.problems.length}>
        <Rows>
          {r.problems.map((p, i) => (
            <Row key={i} title={p.title} badge={<SeverityBadge severity={p.severity} />}>
              {p.evidence && (
                <pre
                  tabIndex={0}
                  aria-label={`Evidence for ${p.title}`}
                  className="bg-muted border-primary overflow-x-auto border-l-2 px-3 py-2 text-[13px]"
                >
                  {p.evidence}
                </pre>
              )}
              <p>{p.explanation}</p>
            </Row>
          ))}
        </Rows>
      </Section>
      <Section title="Recommendations" empty={!r.recommendations.length}>
        <Rows>
          {r.recommendations.map((x, i) => {
            const risk = risks[x.risk] ?? { label: words(x.risk), tone: "amber" as const };
            return (
              <Row key={i} title={x.title} badge={<Badge tone={risk.tone}>{risk.label}</Badge>}>
                <ol className="marker:text-accent-text list-decimal space-y-1 pl-5">
                  {x.steps.map((s, j) => (
                    <li key={j}>{s}</li>
                  ))}
                </ol>
                {x.command && <CodeBlock code={x.command} label="Command to review and run" />}
              </Row>
            );
          })}
        </Rows>
      </Section>
      <Section title="Check that it worked" empty={!r.verification_steps.length}>
        <Bullets items={r.verification_steps} ordered />
      </Section>
      <Section title="Prevent it next time" empty={!r.prevention.length}>
        <Bullets items={r.prevention} />
      </Section>
    </>
  );
}
