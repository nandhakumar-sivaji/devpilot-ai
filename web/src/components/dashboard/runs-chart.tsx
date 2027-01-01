"use client";

import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Day = { day: string; runs: number };

const label = (day: unknown) =>
  new Date(`${String(day)}T00:00:00Z`).toLocaleDateString("en", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });

export default function RunsChart({ days }: { days: Day[] }) {
  const total = days.reduce((sum, d) => sum + d.runs, 0);
  return (
    <figure className="p-5">
      <div className="h-44" aria-hidden="true">
        <ResponsiveContainer>
          <BarChart data={days} margin={{ left: -28, right: 4, top: 4 }} accessibilityLayer={false}>
            <XAxis
              dataKey="day"
              tickFormatter={label}
              tickLine={false}
              axisLine={{ stroke: "var(--border)" }}
              tick={{ fill: "var(--muted-foreground)", fontSize: 12 }}
              minTickGap={28}
            />
            <YAxis
              allowDecimals={false}
              tickLine={false}
              axisLine={false}
              tick={{ fill: "var(--muted-foreground)", fontSize: 12 }}
            />
            <Tooltip
              cursor={{ fill: "var(--muted)" }}
              labelFormatter={label}
              contentStyle={{
                background: "var(--card)",
                border: "1px solid var(--border)",
                borderRadius: 8,
              }}
              itemStyle={{ color: "var(--foreground)" }}
            />
            <Bar
              dataKey="runs"
              name="Runs"
              fill="var(--primary)"
              radius={[4, 4, 0, 0]}
              maxBarSize={24}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="text-muted-foreground mt-2 text-sm">
        {total} {total === 1 ? "run" : "runs"} in the last 14 days
      </figcaption>
    </figure>
  );
}
