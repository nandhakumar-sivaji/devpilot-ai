import type { JsonSchema } from "@/types/agents";

/** Follows a reference to the shared definitions of the schema. */
export function resolve(schema: JsonSchema, root: JsonSchema): JsonSchema {
  if (!schema.$ref) return schema;
  return root.$defs?.[schema.$ref.split("/").pop() ?? ""] ?? {};
}

/** Splits "text or nothing" into the text part and whether nothing is allowed. */
export function optional(schema: JsonSchema): [JsonSchema, boolean] {
  if (!schema.anyOf) return [schema, false];
  const real = schema.anyOf.find((s) => s.type !== "null") ?? {};
  return [real, schema.anyOf.some((s) => s.type === "null")];
}

export function blank(input: JsonSchema, root: JsonSchema): unknown {
  const [schema, nullable] = optional(resolve(input, root));
  if (nullable) return null;
  if (schema.enum) return schema.enum[0];
  if (schema.type === "array") return [];
  if (schema.properties)
    return Object.fromEntries(
      Object.entries(schema.properties).map(([key, value]) => [key, blank(value, root)]),
    );
  return schema.type === "integer" ? 0 : "";
}

const label = (key: string) => {
  const text = key.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

/** A plain Markdown version of any result, for tickets and pull requests. */
export function toMarkdown(result: Record<string, unknown>): string {
  const lines: string[] = [`# ${String(result.title ?? "Result")}`, ""];
  const text = (value: unknown): string =>
    Array.isArray(value)
      ? value.map(text).join("; ")
      : value && typeof value === "object"
        ? Object.values(value).map(text).join(", ")
        : String(value);
  const isCode = (key: string) => /code|patch|command/.test(key);
  for (const [key, value] of Object.entries(result)) {
    if (key === "title" || value === null || value === "") continue;
    if (Array.isArray(value) && value.length === 0) continue;
    lines.push(`## ${label(key)}`, "");
    if (!Array.isArray(value)) {
      lines.push(isCode(key) ? `\`\`\`\n${String(value)}\n\`\`\`` : String(value), "");
      continue;
    }
    for (const item of value as unknown[]) {
      if (!item || typeof item !== "object") {
        lines.push(`- ${String(item)}`);
        continue;
      }
      const [first, ...rest] = Object.entries(item);
      lines.push(`- **${text(first[1])}**`);
      for (const [name, part] of rest) {
        if (part === null || part === "" || (Array.isArray(part) && !part.length)) continue;
        if (isCode(name)) lines.push(`  \`\`\`\n${String(part).replace(/^/gm, "  ")}\n  \`\`\``);
        else lines.push(`  - ${label(name)}: ${text(part)}`);
      }
    }
    lines.push("");
  }
  return `${lines.join("\n").trimEnd()}\n`;
}
