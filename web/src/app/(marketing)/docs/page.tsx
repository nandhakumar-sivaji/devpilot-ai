import type { Metadata } from "next";
import Link from "next/link";
import { site } from "@/lib/site";

export const metadata: Metadata = { title: "Documentation" };

const sections: { id: string; title: string; body: React.ReactNode }[] = [
  {
    id: "start",
    title: "Get started",
    body: (
      <ol className="list-decimal space-y-2 pl-5">
        <li>
          <Link href="/register">Create an account</Link>. You get a workspace of your own.
        </li>
        <li>Create a project and describe what it does. The assistants use this as context.</li>
        <li>Choose an assistant, paste your requirement, code or log, and run it.</li>
        <li>Edit the result if you need to. It stays in your workspace.</li>
      </ol>
    ),
  },
  {
    id: "assistants",
    title: "What to give each assistant",
    body: (
      <ul className="space-y-2">
        <li>
          <strong>Requirements:</strong> what the software should do, for whom, and any limits.
        </li>
        <li>
          <strong>Architecture:</strong> the goals, expected load and technology you already use.
        </li>
        <li>
          <strong>Code review and testing:</strong> one file or function at a time gives the best
          results.
        </li>
        <li>
          <strong>Bug investigation:</strong> the full stack trace, plus the code it points to.
        </li>
        <li>
          <strong>DevOps:</strong> the failing step with the lines just before the first error.
        </li>
      </ul>
    ),
  },
  {
    id: "workspace",
    title: "AI Workspace",
    body: (
      <p>
        Write a message and the coordinator decides which assistant should handle it. A saved result
        belongs to the workspace. The conversation itself is visible only to you.
      </p>
    ),
  },
  {
    id: "ai-provider",
    title: "Connect an AI provider",
    body: (
      <div className="space-y-3">
        <p>
          The assistants need a language model. The person who runs this installation sets it up in
          the file <code>api/.env</code>:
        </p>
        <ol className="list-decimal space-y-2 pl-5">
          <li>
            Set <code>OPENAI_API_KEY</code> to a key from the provider.
          </li>
          <li>
            For a provider other than OpenAI, also set <code>OPENAI_BASE_URL</code> and{" "}
            <code>OPENAI_MODEL</code>. It must offer the OpenAI Chat Completions API with structured
            outputs.
          </li>
          <li>
            Restart with <code>scripts\\stop.ps1</code> and <code>scripts\\start.ps1</code>.
          </li>
        </ol>
        <p>Without a key the assistants say so. They never show an invented result.</p>
      </div>
    ),
  },
  {
    id: "github",
    title: "Use a GitHub repository",
    body: (
      <p>
        Add a repository on the Repositories page, then choose it when you start an assistant.
        Public repositories work right away. Private ones need a read-only GitHub App that the
        person who runs this installation sets up. DevPilot AI never writes to a repository.
      </p>
    ),
  },
  {
    id: "roles",
    title: "Roles in a workspace",
    body: (
      <ul className="space-y-2">
        <li>
          <strong>Viewer:</strong> reads everything in the workspace.
        </li>
        <li>
          <strong>Member:</strong> also creates and edits projects, repositories and results.
        </li>
        <li>
          <strong>Admin:</strong> also manages members and deletes projects.
        </li>
        <li>
          <strong>Owner:</strong> also chooses other owners. A workspace always has at least one.
        </li>
      </ul>
    ),
  },
  {
    id: "data",
    title: "What happens to your input",
    body: (
      <p>
        Your input is stored in your workspace and sent to the language model that this installation
        is set up to use. Common key and password patterns are removed first, but this cannot catch
        everything, so remove secrets before you paste.
      </p>
    ),
  },
];

export default function DocsPage() {
  return (
    <div className="container-page grid gap-12 py-16 lg:grid-cols-[14rem_1fr] lg:py-24">
      <nav aria-label="On this page" className="lg:sticky lg:top-28 lg:self-start">
        <ul className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-medium lg:flex-col">
          {sections.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`} className="hover:text-accent-text">
                {s.title}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <div className="[&_li_a]:text-accent-text max-w-2xl [&_li_a]:underline">
        <h1 className="text-section">Documentation</h1>
        {sections.map((s) => (
          <section key={s.id} id={s.id} className="mt-12">
            <h2 className="text-xl font-semibold">{s.title}</h2>
            <div className="text-muted-foreground mt-4">{s.body}</div>
          </section>
        ))}
        <p className="mt-12 border-t pt-6">
          Setup, API and architecture guides are in the{" "}
          <a
            href={site.github}
            target="_blank"
            rel="noreferrer"
            className="text-accent-text underline"
          >
            GitHub repository
          </a>
          .
        </p>
      </div>
    </div>
  );
}
