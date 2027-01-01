"use client";

import { useTheme } from "next-themes";
import { useEffect, useId, useState } from "react";
import { Loader } from "@/components/shared/loader";
import { CodeBlock } from "./result-parts";

/** Draws Mermaid text in the browser. The library is large, so it loads only on this page. */
export function Diagram({ source, label }: { source: string; label: string }) {
  const { resolvedTheme } = useTheme();
  const id = `diagram${useId().replace(/\W/g, "")}`;
  const [svg, setSvg] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    void (async () => {
      try {
        const { default: mermaid } = await import("mermaid");
        const dark = resolvedTheme !== "light";
        mermaid.initialize({
          startOnLoad: false,
          // Labels are shown as text. Links and scripts inside a diagram do not work.
          securityLevel: "strict",
          theme: "base",
          fontFamily: "inherit",
          themeVariables: {
            darkMode: dark,
            background: dark ? "#111010" : "#ffffff",
            primaryColor: dark ? "#1c1919" : "#f1ede8",
            primaryTextColor: dark ? "#fafafa" : "#121010",
            primaryBorderColor: dark ? "#ff5a68" : "#c41022",
            lineColor: dark ? "#aca4a4" : "#5f5757",
            edgeLabelBackground: dark ? "#111010" : "#ffffff",
          },
        });
        const drawn = await mermaid.render(id, source);
        if (current) setSvg(drawn.svg);
      } catch {
        document.getElementById(`d${id}`)?.remove();
        if (current) setFailed(true);
      }
    })();
    return () => {
      current = false;
    };
  }, [id, source, resolvedTheme]);

  return (
    <div className="space-y-4 p-5">
      {failed ? (
        <p role="alert" className="text-destructive text-sm">
          The diagram could not be drawn. Its source is below.
        </p>
      ) : svg ? (
        <div
          role="img"
          aria-label={label}
          tabIndex={0}
          className="overflow-x-auto [&_svg]:mx-auto [&_svg]:h-auto"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      ) : (
        <Loader label="Drawing the diagram" />
      )}
      <details className="text-sm" open={failed || undefined}>
        <summary className="cursor-pointer font-medium">Mermaid source</summary>
        <div className="mt-3">
          <CodeBlock code={source} label={`${label} source`} />
        </div>
      </details>
    </div>
  );
}
