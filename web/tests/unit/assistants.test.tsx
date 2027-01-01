import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { emptyValues, missing, requestBody } from "@/features/assistants/assistant-form";
import { assistants } from "@/features/assistants/config";
import { ResultEditor } from "@/features/assistants/result-editor";
import { blank, toMarkdown } from "@/features/assistants/result-json";
import { splitAnswer } from "@/features/workspace/chat";
import type { AgentKey, JsonSchema } from "@/types/agents";

const schema: JsonSchema = {
  type: "object",
  properties: {
    title: { type: "string" },
    tasks: { type: "array", items: { $ref: "#/$defs/Task" } },
  },
  $defs: {
    Task: {
      type: "object",
      properties: {
        name: { type: "string" },
        size: { type: "string", enum: ["small", "large"] },
        line: { anyOf: [{ type: "integer" }, { type: "null" }] },
      },
    },
  },
};

describe("assistant forms", () => {
  it.each(Object.keys(assistants) as AgentKey[])(
    "%s needs input, and its example is enough",
    (key) => {
      const config = assistants[key];
      const values = emptyValues(config);
      expect(missing(config, values)).not.toBeNull();
      expect(
        missing(config, { ...values, text: { ...values.text, ...config.example } }),
      ).toBeNull();
    },
  );

  it("sends repository fields only when a repository is chosen", () => {
    const values = emptyValues(assistants.code_review, "p1");
    expect(requestBody(assistants.code_review, values)).toEqual({
      code: "",
      filename: "",
      focus: "",
      project_id: "p1",
    });
    const repository = { repository_id: "r1", paths: ["a.py"] };
    expect(missing(assistants.code_review, { ...values, repository })).toBeNull();
    expect(requestBody(assistants.code_review, { ...values, repository })).toMatchObject(
      repository,
    );
  });
});

describe("results", () => {
  it("creates empty items from the schema", () => {
    expect(blank(schema.properties!.tasks.items!, schema)).toEqual({
      name: "",
      size: "small",
      line: null,
    });
  });

  it("writes Markdown without empty parts", () => {
    const text = toMarkdown({
      title: "Cart",
      summary: "Short.",
      risks: [],
      findings: [{ title: "Crash", line: 2, suggested_patch: "a\nb" }],
    });
    expect(text).toBe(
      "# Cart\n\n## Summary\n\nShort.\n\n## Findings\n\n- **Crash**\n  - Line: 2\n  ```\n  a\n  b\n  ```\n",
    );
  });

  it("edits text, adds and removes items", async () => {
    let latest: unknown;
    function Editor() {
      const [value, setValue] = useState<unknown>({ title: "Old", tasks: [] });
      latest = value;
      return (
        <ResultEditor
          schema={schema}
          root={schema}
          name="result"
          value={value}
          onChange={setValue}
        />
      );
    }
    const user = userEvent.setup();
    render(<Editor />);
    await user.clear(screen.getByLabelText("Title"));
    await user.type(screen.getByLabelText("Title"), "New");
    await user.click(screen.getByRole("button", { name: "Add to tasks" }));
    await user.selectOptions(screen.getByLabelText("Size"), "large");
    await user.type(screen.getByLabelText("Line"), "7");
    expect(latest).toEqual({ title: "New", tasks: [{ name: "", size: "large", line: 7 }] });
    await user.click(screen.getByRole("button", { name: "Remove tasks 1" }));
    expect(latest).toEqual({ title: "New", tasks: [] });
  });
});

describe("chat answers", () => {
  it("separates the link to the saved result", () => {
    expect(splitAnswer("Done.\n\n[Open Cart](/dashboard/code-review/0a1b-2c)")).toEqual({
      text: "Done.",
      link: ["Open Cart", "/dashboard/code-review/0a1b-2c"],
    });
  });

  it("does not turn other links into buttons", () => {
    const text = "See [this](https://example.com/x)";
    expect(splitAnswer(text)).toEqual({ text });
  });
});
