import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

import type { FactorDistributionRow, FactorsResponse } from "../api";

const COLORS = [
  "#67e8f9",
  "#8ef3c8",
  "#fbbf24",
  "#fb7185",
  "#c084fc",
  "#93c5fd",
  "#d1d5db",
];

type FactorPieChartProps = {
  rows: FactorDistributionRow[];
  summaryTable: FactorsResponse["summary_table"] | null;
};

function getBarWidth(percentage: number) {
  return `${Math.max(percentage, 4)}%`;
}

export function FactorPieChart({ rows, summaryTable }: FactorPieChartProps) {
  const chartRows = rows.filter((row) => row.count > 0);
  const totalSignals = chartRows.reduce((sum, row) => sum + row.count, 0);
  const activeCategories = chartRows.length;
  const dictionaryRows = summaryTable?.category_priority_breakdown.length ?? 0;

  return (
    <div className="space-y-6">
      <div className="rounded-[30px] border border-white/10 bg-gradient-to-br from-white/10 via-white/[0.06] to-transparent p-5">
        <div className="mb-4 flex flex-wrap gap-3">
          <div className="rounded-full border border-white/10 bg-slate-950/38 px-4 py-2 text-[11px] uppercase tracking-[0.24em] text-white/58">
            {activeCategories} active categories
          </div>
          <div className="rounded-full border border-white/10 bg-slate-950/38 px-4 py-2 text-[11px] uppercase tracking-[0.24em] text-white/58">
            {dictionaryRows} dictionary rows
          </div>
        </div>

        <div className="mx-auto max-w-[420px]">
          <div className="relative aspect-square">
            <div className="absolute inset-0 rounded-full bg-[radial-gradient(circle_at_center,rgba(103,232,249,0.16),transparent_58%)] blur-2xl" />
            <ResponsiveContainer width="100%" height="100%">
              <PieChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                <Pie
                  data={chartRows}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius="58%"
                  outerRadius="84%"
                  paddingAngle={3}
                  stroke="rgba(255,255,255,0.88)"
                  strokeWidth={2}
                >
                  {chartRows.map((entry, index) => (
                    <Cell key={entry.category} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "rgba(5, 10, 25, 0.94)",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "18px",
                    backdropFilter: "blur(18px)",
                    boxShadow: "0 20px 40px rgba(2,8,23,0.35)",
                  }}
                  formatter={(value: number, _name, item) => [
                    `${value} signals`,
                    `${item.payload.category} (${item.payload.percentage}%)`,
                  ]}
                />
              </PieChart>
            </ResponsiveContainer>

            <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
              <div className="rounded-full border border-white/10 bg-slate-950/80 px-6 py-4 text-center shadow-2xl backdrop-blur-xl">
                <p className="font-display text-[10px] uppercase tracking-[0.28em] text-white/42">
                  Signal Total
                </p>
                <p className="mt-1 font-display text-3xl text-white">{totalSignals}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-3">
        {rows.map((row, index) => (
          <div
            key={row.category}
            className="rounded-[26px] border border-white/10 bg-gradient-to-r from-white/10 via-white/[0.05] to-transparent px-5 py-4"
          >
            <div className="flex items-center justify-between gap-4">
              <div className="flex min-w-0 items-center gap-3">
                <span
                  className="h-3.5 w-3.5 shrink-0 rounded-full shadow-[0_0_18px_rgba(255,255,255,0.18)]"
                  style={{ backgroundColor: COLORS[index % COLORS.length] }}
                />
                <div className="min-w-0">
                  <p className="truncate text-base text-white/88">{row.category}</p>
                  <p className="text-xs uppercase tracking-[0.18em] text-white/42">
                    {row.count} signals
                  </p>
                </div>
              </div>
              <div className="text-right">
                <p className="font-display text-lg text-white">{row.percentage.toFixed(2)}%</p>
              </div>
            </div>

            <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-white/8">
              <div
                className="h-full rounded-full"
                style={{
                  width: getBarWidth(row.percentage),
                  background: `linear-gradient(90deg, ${COLORS[index % COLORS.length]}, rgba(255,255,255,0.92))`,
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
