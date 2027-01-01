"use client";

import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import type { JsonSchema } from "@/types/agents";
import { blank, optional, resolve } from "./result-json";
import { words } from "./result-parts";

type Props = {
  schema: JsonSchema;
  root: JsonSchema;
  name: string;
  value: unknown;
  onChange: (value: unknown) => void;
};

/** Builds the edit form from the same schema that the API uses to check the result. */
export function ResultEditor({ schema: input, root, name, value, onChange }: Props) {
  const [schema, nullable] = optional(resolve(input, root));
  const label = words(name);

  if (schema.type === "array" && schema.items) {
    const items = Array.isArray(value) ? value : [];
    const itemSchema = resolve(schema.items, root);
    const isObject = Boolean(itemSchema.properties);
    return (
      <fieldset className="space-y-3">
        <legend className="mb-2 font-semibold">{label}</legend>
        {items.map((item: unknown, index) => (
          <div key={index} className={isObject ? "rounded-lg border p-4" : undefined}>
            <div className="flex items-start gap-2">
              <div className="min-w-0 flex-1">
                <ResultEditor
                  schema={itemSchema}
                  root={root}
                  name={`${name} ${index + 1}`}
                  value={item}
                  onChange={(next) => onChange(items.map((old, i) => (i === index ? next : old)))}
                />
              </div>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`Remove ${label.toLowerCase()} ${index + 1}`}
                onClick={() => onChange(items.filter((_, i) => i !== index))}
              >
                <Trash2 />
              </Button>
            </div>
          </div>
        ))}
        <Button
          variant="outline"
          size="sm"
          aria-label={`Add to ${label.toLowerCase()}`}
          onClick={() => onChange([...items, blank(itemSchema, root)])}
        >
          <Plus /> Add
        </Button>
      </fieldset>
    );
  }

  if (schema.properties) {
    const record = (value ?? {}) as Record<string, unknown>;
    return (
      <div className="space-y-5">
        {Object.entries(schema.properties).map(([key, property]) => (
          <ResultEditor
            key={key}
            schema={property}
            root={root}
            name={key}
            value={record[key]}
            onChange={(next) => onChange({ ...record, [key]: next })}
          />
        ))}
      </div>
    );
  }

  if (schema.enum)
    return (
      <Field label={label}>
        <Select value={String(value)} onChange={(e) => onChange(e.target.value)}>
          {schema.enum.map((option) => (
            <option key={option} value={option}>
              {words(option)}
            </option>
          ))}
        </Select>
      </Field>
    );

  if (schema.type === "integer")
    return (
      <Field label={label}>
        <Input
          type="number"
          min={1}
          value={typeof value === "number" ? value : ""}
          onChange={(e) =>
            onChange(e.target.value === "" ? null : Math.trunc(Number(e.target.value)))
          }
        />
      </Field>
    );

  const text = typeof value === "string" ? value : "";
  const isCode = /code|patch|command/.test(name);
  return (
    <Field label={label}>
      <Textarea
        rows={1}
        spellCheck={!isCode}
        className={`field-sizing-content min-h-11 ${isCode ? "font-mono text-[13px]" : ""}`}
        value={text}
        onChange={(e) => onChange(nullable && e.target.value === "" ? null : e.target.value)}
      />
    </Field>
  );
}
