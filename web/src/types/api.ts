export type ApiErrorBody = {
  error: { code: string; message: string; details: { field: string; message: string }[] | null };
};

export type Role = "viewer" | "member" | "admin" | "owner";

export type User = {
  id: string;
  email: string;
  full_name: string;
  email_verified_at: string | null;
  created_at: string;
};

export type Membership = { id: string; name: string; role: Role; is_demo: boolean };
export type Me = { user: User; organizations: Membership[] };
export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
export type EmailMessage = { message: string; delivery: "email" | "local_outbox" };

export type Project = {
  id: string;
  name: string;
  description: string;
  tech_stack: string;
  status: "active" | "archived";
  is_sample: boolean;
  created_at: string;
  updated_at: string;
};

export type Repository = {
  id: string;
  full_name: string;
  provider: string;
  default_branch: string;
  project_id: string | null;
  is_sample: boolean;
  created_at: string;
};

export type Member = {
  user_id: string;
  full_name: string;
  email: string;
  role: Role;
  joined_at: string;
};

export type Notification = {
  id: string;
  title: string;
  body: string;
  link: string | null;
  read_at: string | null;
  created_at: string;
};

export type Activity = {
  id: string;
  action: string;
  summary: string;
  link: string | null;
  is_sample: boolean;
  created_at: string;
};

export type RunStatus = "queued" | "running" | "succeeded" | "failed";

export type AgentRun = {
  id: string;
  agent: string;
  status: RunStatus;
  title: string;
  project_id: string | null;
  error: string | null;
  model: string | null;
  input_tokens: number;
  output_tokens: number;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  is_sample: boolean;
};

export type Overview = {
  stats: {
    projects: number;
    requirements: number;
    code_reviews: number;
    tests: number;
    sample_projects: number;
    sample_requirements: number;
    sample_code_reviews: number;
    sample_tests: number;
  };
  activity: Activity[];
  projects: Project[];
  runs: AgentRun[];
  runs_per_day: { day: string; runs: number }[];
};

export type SearchHit = { kind: string; id: string; title: string; link: string };
