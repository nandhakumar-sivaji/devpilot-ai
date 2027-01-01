import type { AgentRun } from "./api";

export type AgentKey =
  "requirements" | "architecture" | "code_review" | "testing" | "bugs" | "devops";

export type JsonSchema = {
  type?: string;
  enum?: string[];
  anyOf?: JsonSchema[];
  $ref?: string;
  $defs?: Record<string, JsonSchema>;
  items?: JsonSchema;
  properties?: Record<string, JsonSchema>;
};

export type AgentInfo = {
  key: AgentKey;
  name: string;
  description: string;
  path: string;
  page: string;
  uses_repository_tools: boolean;
  result_schema: JsonSchema;
};

export type AgentsStatus = {
  configured: boolean;
  worker_online: boolean;
  model: string | null;
  runs_today: number;
  daily_limit: number;
  agents: AgentInfo[];
};

export type RunStep = { name: string; ms: number; detail?: string };
export type RunDetail = AgentRun & { steps: RunStep[]; link: string | null };

export type ArtifactRow = {
  id: string;
  title: string;
  project_id: string | null;
  is_sample: boolean;
  created_at: string;
  updated_at: string;
};

export type Artifact<R = Record<string, unknown>> = ArtifactRow & {
  agent_run_id: string | null;
  created_by: string | null;
  input: Record<string, unknown>;
  result: R;
  diagrams: Record<string, string>;
};

type Titled = { title: string; summary: string };
export type Severity = "critical" | "high" | "medium" | "low" | "info";

export type RequirementsResult = Titled & {
  functional_requirements: { title: string; description: string; priority: string }[];
  non_functional_requirements: { category: string; description: string }[];
  user_stories: { role: string; goal: string; benefit: string; acceptance_criteria: string[] }[];
  acceptance_criteria: string[];
  technical_recommendations: { title: string; reason: string }[];
  development_tasks: { title: string; description: string; size: string }[];
  open_questions: string[];
};

export type ArchitectureResult = Titled & {
  recommended_architecture: string;
  reasoning: string;
  components: { name: string; responsibility: string; technology: string; kind: string }[];
  connections: { source: string; target: string; label: string }[];
  api_endpoints: { method: string; path: string; purpose: string }[];
  database_entities: {
    name: string;
    purpose: string;
    fields: { name: string; type: string; key: string }[];
  }[];
  relationships: { source: string; target: string; kind: string }[];
  technology_recommendations: { title: string; reason: string }[];
  development_phases: { name: string; goals: string[] }[];
  risks: string[];
};

export type CodeReviewResult = Titled & {
  findings: {
    title: string;
    category: string;
    severity: Severity;
    file: string;
    start_line: number | null;
    end_line: number | null;
    explanation: string;
    recommendation: string;
    suggested_patch: string | null;
  }[];
  not_checked: string[];
};

export type TestingResult = Titled & {
  framework: string;
  test_cases: { name: string; kind: string; scenario: string; expected: string }[];
  test_filename: string;
  test_code: string;
  assumptions: string[];
};

export type BugsResult = Titled & {
  root_causes: { cause: string; likelihood: string; evidence: string }[];
  relevant_files: { file: string; line: number | null; reason: string }[];
  debugging_steps: string[];
  proposed_fix: string;
  fix_code: string | null;
  regression_tests: { name: string; scenario: string }[];
};

export type DevopsResult = Titled & {
  problems: { title: string; severity: Severity; evidence: string; explanation: string }[];
  recommendations: { title: string; steps: string[]; command: string | null; risk: string }[];
  verification_steps: string[];
  prevention: string[];
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  agent_run_id: string | null;
};

export type ConversationRow = {
  id: string;
  title: string;
  project_id: string | null;
  created_at: string;
  updated_at: string;
};

export type Conversation = ConversationRow & { messages: ChatMessage[]; run: AgentRun | null };

export type Usage = {
  days: number;
  calls: number;
  input_tokens: number;
  output_tokens: number;
  runs_today: number;
  daily_limit: number;
  by_agent: {
    agent: string;
    model: string;
    calls: number;
    input_tokens: number;
    output_tokens: number;
  }[];
  per_day: { day: string; input_tokens: number; output_tokens: number }[];
};
