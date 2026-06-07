import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { ForecastRow } from "../api";
import { DateRangePicker } from "./DateRangePicker";
import { GlassCard } from "./GlassCard";

type ForecastPanelProps = {
  startDate: string;
  endDate: string;
  onStartDateChange: (value: string) => void;
  onEndDateChange: (value: string) => void;
  onForecast: () => void;
  rows: ForecastRow[];
  isLoading: boolean;
  error: string | null;
};

function formatRate(value: number) {
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function ForecastPanel({
  startDate,
  endDate,
  onStartDateChange,
  onEndDateChange,
  onForecast,
  rows,
  isLoading,
  error,
}: ForecastPanelProps) {
  return (
    <GlassCard className="space-y-6 p-6 md:p-8">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div>
          <p className="font-display text-xs uppercase tracking-[0.35em] text-aqua/70">
            Future Outlook
          </p>
          <h2 className="mt-2 font-display text-2xl text-white">Recursive USD/KRW Forecast</h2>
        </div>
        <button
          className="rounded-2xl border border-aqua/40 bg-aqua/14 px-5 py-3 font-display text-sm text-aqua transition hover:border-aqua/70 hover:bg-aqua/20 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={onForecast}
          disabled={isLoading || !startDate || !endDate}
        >
          {isLoading ? "Forecasting..." : "Forecast USD/KRW"}
        </button>
      </div>

      <DateRangePicker
        label="Forecast Range"
        startDate={startDate}
        endDate={endDate}
        onStartDateChange={onStartDateChange}
        onEndDateChange={onEndDateChange}
      />

      {error ? (
        <div className="rounded-2xl border border-rose-300/25 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">
          {error}
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.5fr)_minmax(360px,1fr)]">
        <div className="rounded-3xl border border-white/8 bg-gradient-to-br from-white/10 via-white/6 to-transparent p-4">
          <div className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={rows}>
                <defs>
                  <linearGradient id="forecastBand" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="#8fdcff" stopOpacity={0.34} />
                    <stop offset="100%" stopColor="#8fdcff" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="forecastLine" x1="0" x2="1" y1="0" y2="0">
                    <stop offset="0%" stopColor="#8ef3c8" />
                    <stop offset="100%" stopColor="#67e8f9" />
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
                />
                <Tooltip
                  contentStyle={{
                    background: "rgba(5, 10, 25, 0.9)",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "20px",
                    backdropFilter: "blur(18px)",
                    boxShadow: "0 20px 40px rgba(2,8,23,0.35)",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="confidence_band_high"
                  stroke="transparent"
                  fill="url(#forecastBand)"
                  activeDot={false}
                />
                <Area
                  type="monotone"
                  dataKey="confidence_band_low"
                  stroke="transparent"
                  fill="rgba(0,0,0,0)"
                  activeDot={false}
                />
                <Line
                  type="monotone"
                  dataKey="predicted_rate"
                  stroke="url(#forecastLine)"
                  strokeWidth={3}
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="max-h-[360px] overflow-auto rounded-3xl border border-white/8 bg-gradient-to-br from-white/10 via-white/6 to-transparent p-4">
          <table className="w-full table-auto border-separate border-spacing-y-2 text-left text-sm text-white/80">
            <thead>
              <tr className="text-white/45">
                <th className="pb-2 font-medium">Date</th>
                <th className="pb-2 font-medium">USD/KRW</th>
                <th className="pb-2 font-medium">Change</th>
                <th className="pb-2 font-medium">Direction</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.date} className="rounded-2xl bg-slate-950/25">
                  <td className="rounded-l-2xl px-3 py-3">{row.date}</td>
                  <td className="px-3 py-3">{formatRate(row.predicted_rate)}</td>
                  <td className="px-3 py-3">{formatRate(row.predicted_change)}</td>
                  <td className="rounded-r-2xl px-3 py-3">
                    <div>{row.predicted_direction}</div>
                    <div className="text-xs text-white/45">
                      {formatRate(row.confidence_band_low)} to {formatRate(row.confidence_band_high)}
                    </div>
                  </td>
                </tr>
              ))}
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-3 py-12 text-center text-white/42">
                    Forecast results will appear here after the model runs.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </div>
    </GlassCard>
  );
}
