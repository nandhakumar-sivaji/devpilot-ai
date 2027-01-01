import type { AgentKey } from "@/types/agents";

export type FormField = {
  name: string;
  label: string;
  hint?: string;
  kind: "text" | "input" | "select";
  rows?: number;
  code?: boolean;
  options?: [value: string, label: string][];
};

export type AssistantConfig = {
  key: AgentKey;
  /** Address under /api/v1. */
  path: string;
  page: string;
  title: string;
  description: string;
  submit: string;
  /** "files": read chosen files. "tools": the assistant looks around in the repository itself. */
  repository?: "files" | "tools";
  fields: FormField[];
  example: Record<string, string>;
  /** Shown below every result. */
  caution: string;
};

const code: FormField = {
  name: "code",
  label: "Code",
  kind: "text",
  rows: 12,
  code: true,
  hint: "Passwords and keys that we recognize are removed before the code is saved or analyzed.",
};
const filename: FormField = {
  name: "filename",
  label: "File name",
  kind: "input",
  hint: "Helps to detect the language. For example: cart.py",
};

const sampleCode = `def apply_discount(prices, percent):
    total = 0
    for i in range(len(prices)):
        total = total + prices[i]
    average = total / len(prices)
    discount = total * percent / 100
    if percent > 100:
        print("invalid discount")
    return {"total": total - discount, "average": average}
`;

export const assistants: Record<AgentKey, AssistantConfig> = {
  requirements: {
    key: "requirements",
    path: "requirements",
    page: "/dashboard/requirements",
    title: "Requirements Analyst",
    description: "Describe what you want to build. You get requirements, user stories and tasks.",
    submit: "Analyze Requirements",
    fields: [
      {
        name: "description",
        label: "What should the software do?",
        kind: "text",
        rows: 8,
        hint: "Write it in your own words. Mention the users, the main tasks and any limits.",
      },
    ],
    example: {
      description:
        "Create a customer management system with authentication, customer CRUD, search, pagination, and PostgreSQL.",
    },
    caution: "Check the requirements with the people who will use the software.",
  },
  architecture: {
    key: "architecture",
    path: "architecture",
    page: "/dashboard/architecture",
    title: "Architecture Designer",
    description:
      "Describe your project. You get components, an API, database entities and diagrams.",
    submit: "Design Architecture",
    fields: [
      {
        name: "description",
        label: "Describe the software project",
        kind: "text",
        rows: 8,
        hint: "Mention the expected number of users, the team and the technology you already use.",
      },
    ],
    example: {
      description:
        "An online booking system for a chain of 12 dental clinics. Patients book and cancel visits, staff manage calendars, and reminders go out by email. A team of three developers knows Python and React.",
    },
    caution: "A design is a starting point. Check it against your own limits and costs.",
  },
  code_review: {
    key: "code_review",
    path: "code-reviews",
    page: "/dashboard/code-review",
    title: "Code Reviewer",
    description: "Submit code to find possible bugs, security concerns and unclear parts.",
    submit: "Review Code",
    repository: "files",
    fields: [
      code,
      filename,
      { name: "focus", label: "What matters most? (optional)", kind: "input" },
    ],
    example: { code: sampleCode, filename: "discount.py", focus: "Correct results for odd input" },
    caution:
      "This review can miss problems. An empty list of findings does not mean that the code is secure or correct.",
  },
  testing: {
    key: "testing",
    path: "testing",
    page: "/dashboard/testing",
    title: "Testing Engineer",
    description: "Submit code to get test cases and a test file.",
    submit: "Generate Tests",
    repository: "files",
    fields: [
      code,
      filename,
      {
        name: "framework",
        label: "Test framework (optional)",
        kind: "input",
        hint: "For example: pytest or Vitest",
      },
    ],
    example: { code: sampleCode, filename: "discount.py", framework: "pytest" },
    caution: "DevPilot AI did not run these tests. Read them, then run them in your own project.",
  },
  bugs: {
    key: "bugs",
    path: "bugs",
    page: "/dashboard/bugs",
    title: "Bug Investigator",
    description: "Paste an error, a stack trace or a log to find likely causes and a fix.",
    submit: "Investigate Bug",
    repository: "tools",
    fields: [
      { name: "error_message", label: "Error message", kind: "input" },
      { name: "stack_trace", label: "Stack trace", kind: "text", rows: 8, code: true },
      { name: "logs", label: "Application log (optional)", kind: "text", rows: 5, code: true },
      { name: "code", label: "Related code (optional)", kind: "text", rows: 6, code: true },
    ],
    example: {
      error_message: "ZeroDivisionError: division by zero",
      stack_trace: `Traceback (most recent call last):
  File "/app/orders/views.py", line 48, in checkout
    totals = apply_discount(cart.prices, coupon.percent)
  File "/app/orders/discount.py", line 5, in apply_discount
    average = total / len(prices)
ZeroDivisionError: division by zero`,
      logs: "INFO checkout started cart=8841 items=0",
      code: "",
    },
    caution:
      "These are possible causes. Confirm one with the debugging steps before you change code.",
  },
  devops: {
    key: "devops",
    path: "devops",
    page: "/dashboard/devops",
    title: "DevOps Assistant",
    description: "Paste a failed build or deployment log to find out what went wrong.",
    submit: "Analyze Problem",
    repository: "tools",
    fields: [
      {
        name: "kind",
        label: "Area",
        kind: "select",
        options: [
          ["ci", "CI/CD pipeline"],
          ["docker", "Docker build"],
          ["nginx", "Nginx"],
          ["deployment", "Deployment"],
          ["aws", "AWS"],
          ["environment", "Environment variables"],
          ["other", "Something else"],
        ],
      },
      { name: "log", label: "Log or error output", kind: "text", rows: 10, code: true },
      {
        name: "configuration",
        label: "Configuration (optional)",
        kind: "text",
        rows: 6,
        code: true,
      },
    ],
    example: {
      kind: "docker",
      log: `#9 [builder 4/6] RUN npm ci
#9 12.41 npm error code EUSAGE
#9 12.41 npm error \`npm ci\` can only install packages when your package.json and package-lock.json are in sync.
#9 ERROR: process "/bin/sh -c npm ci" did not complete successfully: exit code: 1`,
      configuration:
        "FROM node:22-alpine AS builder\nWORKDIR /app\nCOPY package.json ./\nRUN npm ci",
    },
    caution:
      "DevPilot AI never runs commands and never changes your infrastructure. Read each command before you run it.",
  },
};
