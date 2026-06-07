import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { HistoryRow } from "../api";

type HistoryLineChartProps = {
  rows: HistoryRow[];
};

type HistoryTooltipProps = {
  active?: boolean;
  label?: string;
  payload?: Array<{
    payload: HistoryRow;
  }>;
};

function formatNumber(value: number | null) {
  if (value == null || Number.isNaN(value)) return "-";
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

function HistoryTooltip({ active, label, payload }: HistoryTooltipProps) {
  if (!active || !payload?.length) return null;

  const row = payload[0].payload;

  return (
    <div className="max-w-[320px] rounded-2xl border border-white/12 bg-slate-950/92 p-4 text-sm text-white shadow-2xl backdrop-blur-2xl">
      <div className="flex items-center justify-between gap-3">
        <p className="font-display text-sm text-white">{label}</p>
        <span className="rounded-full border border-aqua/20 bg-aqua/10 px-2.5 py-1 text-[10px] uppercase tracking-[0.2em] text-aqua">
          {row.direction}
        </span>
      </div>
      <div className="mt-3 grid grid-cols-2 gap-3 text-xs text-white/65">
        <div className="rounded-xl border border-white/8 bg-white/4 px-3 py-2">
          <p className="uppercase tracking-[0.18em] text-white/40">Rate</p>
          <p className="mt-1 text-sm text-white">{formatNumber(row.rate)}</p>
        </div>
        <div className="rounded-xl border border-white/8 bg-white/4 px-3 py-2">
          <p className="uppercase tracking-[0.18em] text-white/40">Change</p>
          <p className="mt-1 text-sm text-white">{formatNumber(row.change)}</p>
        </div>
      </div>
      <div className="mt-3 rounded-xl border border-white/8 bg-white/4 px-3 py-3">
        <p className="text-[10px] uppercase tracking-[0.2em] text-white/42">Factor Summary</p>
        <p className="mt-2 break-words leading-5 text-white/72">
          {row.factor_summary || "No factor note"}
        </p>
      </div>
    </div>
  );
}

export function HistoryLineChart({ rows }: HistoryLineChartProps) {
  return (
    <div className="h-[420px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ left: 8, right: 8, top: 16, bottom: 8 }}>
          <defs>
            <linearGradient id="historyLineGlow" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0%" stopColor="#67e8f9" />
              <stop offset="55%" stopColor="#8fdcff" />
              <stop offset="100%" stopColor="#c2c9ff" />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="rgba(255,255,255,0.08)" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: "rgba(255,255,255,0.54)", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            minTickGap={28}
          />
          <YAxis
            tick={{ fill: "rgba(255,255,255,0.54)", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            domain={["dataMin - 8", "dataMax + 8"]}
            tickFormatter={(value) => formatNumber(value)}
          />
          <Tooltip
            cursor={{ stroke: "rgba(103,232,249,0.22)", strokeWidth: 1 }}
            content={<HistoryTooltip />}
            wrapperStyle={{ outline: "none", zIndex: 30 }}
          />
          <Line
            type="monotone"
            dataKey="rate"
            stroke="url(#historyLineGlow)"
            strokeWidth={3}
            dot={false}
            activeDot={{ r: 5, strokeWidth: 0, fill: "#67e8f9" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
