import type { ForecastRow, MetricsPayload, SummaryResponse } from "../api";
import { GlassCard } from "./GlassCard";

type MetricCardsProps = {
  summary: SummaryResponse | null;
  forecastRows: ForecastRow[];
  metrics: MetricsPayload | null;
};

function average(values: number[]) {
  if (values.length === 0) return null;
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function formatValue(value: number | null | undefined, digits = 2) {
  if (value == null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function MetricCards({ summary, forecastRows, metrics }: MetricCardsProps) {
  const forecastRates = forecastRows.map((row) => row.predicted_rate);
  const forecastAverage = average(forecastRates);
  const forecastHigh = forecastRates.length ? Math.max(...forecastRates) : null;
  const forecastLow = forecastRates.length ? Math.min(...forecastRates) : null;
  const testMetrics = metrics?.metrics?.test_metrics;

  const cards = [
    {
      label: "Latest USD/KRW",
      value: formatValue(summary?.latest_rate),
      hint: summary?.end_date ?? "No data",
    },
    {
      label: "Latest Direction",
      value: summary?.latest_direction ?? "—",
      hint: summary?.latest_change == null ? "No daily delta" : `Change ${formatValue(summary.latest_change)}`,
    },
    {
      label: "Forecast Average",
      value: formatValue(forecastAverage),
      hint: "Mean predicted rate",
    },
    {
      label: "Forecast High",
      value: formatValue(forecastHigh),
      hint: "Max predicted rate",
    },
    {
      label: "Forecast Low",
      value: formatValue(forecastLow),
      hint: "Min predicted rate",
    },
    {
      label: "Model MAE / RMSE",
      value: testMetrics ? `${formatValue(testMetrics.mae)} / ${formatValue(testMetrics.rmse)}` : "Model not trained yet",
      hint: "Test split",
    },
    {
      label: "Model MAPE",
      value: testMetrics ? `${formatValue(testMetrics.mape)}%` : "Model not trained yet",
      hint: testMetrics ? `Direction ${formatValue(testMetrics.direction_accuracy)}%` : "Train to unlock metrics",
    },
  ];

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {cards.map((card) => (
        <GlassCard key={card.label} className="overflow-hidden p-0">
          <div className="h-full rounded-3xl border border-white/4 bg-gradient-to-br from-white/10 via-white/6 to-transparent p-5">
            <p className="font-display text-xs uppercase tracking-[0.28em] text-white/45">
              {card.label}
            </p>
            <p className="mt-4 font-display text-xl leading-8 text-white">{card.value}</p>
            <p className="mt-2 text-sm text-white/52">{card.hint}</p>
          </div>
        </GlassCard>
      ))}
    </div>
  );
}
