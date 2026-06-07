import { useEffect, useMemo, useState } from "react";

import {
  type FactorDistributionRow,
  type FactorsResponse,
  type ForecastRow,
  type HistoryRow,
  type MetricsPayload,
  type SummaryResponse,
  forecastUsdKrw,
  getFactors,
  getHistory,
  getMetrics,
  getSummary,
  trainModel,
} from "./api";
import { DateRangePicker } from "./components/DateRangePicker";
import { FactorPieChart } from "./components/FactorPieChart";
import { ForecastPanel } from "./components/ForecastPanel";
import { GlassCard } from "./components/GlassCard";
import { HistoryLineChart } from "./components/HistoryLineChart";
import { HistoryMarketBoard } from "./components/HistoryMarketBoard";
import { MetricCards } from "./components/MetricCards";

function formatDate(date: Date) {
  return date.toISOString().slice(0, 10);
}

function shiftDays(dateString: string, amount: number) {
  const date = new Date(dateString);
  date.setDate(date.getDate() + amount);
  return formatDate(date);
}

function nextBusinessDay(dateString: string) {
  const date = new Date(dateString);
  do {
    date.setDate(date.getDate() + 1);
  } while (date.getDay() === 0 || date.getDay() === 6);
  return formatDate(date);
}

function addBusinessDays(dateString: string, count: number) {
  const date = new Date(dateString);
  let remaining = count;
  while (remaining > 0) {
    date.setDate(date.getDate() + 1);
    if (date.getDay() !== 0 && date.getDay() !== 6) {
      remaining -= 1;
    }
  }
  return formatDate(date);
}

export default function App() {
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [historyRows, setHistoryRows] = useState<HistoryRow[]>([]);
  const [factorRows, setFactorRows] = useState<FactorDistributionRow[]>([]);
  const [factorSummaryTable, setFactorSummaryTable] = useState<FactorsResponse["summary_table"] | null>(null);
  const [metrics, setMetrics] = useState<MetricsPayload | null>(null);
  const [forecastRows, setForecastRows] = useState<ForecastRow[]>([]);

  const [historyStartDate, setHistoryStartDate] = useState("");
  const [historyEndDate, setHistoryEndDate] = useState("");
  const [forecastStartDate, setForecastStartDate] = useState("");
  const [forecastEndDate, setForecastEndDate] = useState("");

  const [loadingHistory, setLoadingHistory] = useState(true);
  const [training, setTraining] = useState(false);
  const [forecasting, setForecasting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [forecastError, setForecastError] = useState<string | null>(null);

  useEffect(() => {
    const bootstrap = async () => {
      try {
        const [summaryPayload, metricsPayload] = await Promise.all([getSummary(), getMetrics()]);
        setSummary(summaryPayload);
        setMetrics(metricsPayload);

        const defaultHistoryStart = shiftDays(summaryPayload.end_date, -365);
        setHistoryStartDate(defaultHistoryStart < summaryPayload.start_date ? summaryPayload.start_date : defaultHistoryStart);
        setHistoryEndDate(summaryPayload.end_date);

        const futureStart = nextBusinessDay(summaryPayload.end_date);
        setForecastStartDate(futureStart);
        setForecastEndDate(addBusinessDays(futureStart, 20));
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : "Failed to load dashboard.");
      }
    };

    void bootstrap();
  }, []);

  useEffect(() => {
    if (!historyStartDate || !historyEndDate) return;

    const loadRange = async () => {
      setLoadingHistory(true);
      setError(null);
      try {
        const [historyPayload, factorsPayload] = await Promise.all([
          getHistory(historyStartDate, historyEndDate),
          getFactors(historyStartDate, historyEndDate),
        ]);
        setHistoryRows(historyPayload.rows);
        setFactorRows(factorsPayload.distribution);
        setFactorSummaryTable(factorsPayload.summary_table);
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : "Failed to load range data.");
      } finally {
        setLoadingHistory(false);
      }
    };

    void loadRange();
  }, [historyEndDate, historyStartDate]);

  const handleTrainModel = async () => {
    setTraining(true);
    setError(null);
    try {
      await trainModel();
      const [summaryPayload, metricsPayload] = await Promise.all([getSummary(), getMetrics()]);
      setSummary(summaryPayload);
      setMetrics(metricsPayload);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Training failed.");
    } finally {
      setTraining(false);
    }
  };

  const handleForecast = async () => {
    setForecasting(true);
    setForecastError(null);
    try {
      const payload = await forecastUsdKrw(forecastStartDate, forecastEndDate);
      setForecastRows(payload.rows);
    } catch (requestError) {
      setForecastError(requestError instanceof Error ? requestError.message : "Forecast failed.");
      setForecastRows([]);
    } finally {
      setForecasting(false);
    }
  };

  const forecastStats = useMemo(() => {
    if (forecastRows.length === 0) return null;
    const values = forecastRows.map((row) => row.predicted_rate);
    return {
      average: values.reduce((sum, value) => sum + value, 0) / values.length,
      high: Math.max(...values),
      low: Math.min(...values),
    };
  }, [forecastRows]);

  return (
    <main className="min-h-screen bg-hero-gradient px-4 py-6 text-white sm:px-6 lg:px-8">
      <div className="mx-auto max-w-[1500px]">
        <div className="tech-shell relative overflow-hidden rounded-[2rem] border border-cyan-300/10 bg-white/5 px-6 py-8 shadow-glass backdrop-blur-2xl sm:px-8 lg:px-10">
          <div className="tech-grid pointer-events-none absolute inset-0 opacity-70" />
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/50 to-transparent" />
          <div className="absolute -left-12 top-8 h-40 w-40 rounded-full bg-aqua/10 blur-3xl" />
          <div className="absolute right-0 top-1/4 h-52 w-52 rounded-full bg-cyan-400/10 blur-3xl" />
          <div className="absolute left-1/3 top-0 h-64 w-64 rounded-full bg-sky-500/10 blur-3xl" />

          <div className="relative z-10 space-y-8">
            <header className="flex justify-center py-2">
              <div className="max-w-5xl text-center">
                <p className="font-display text-xs uppercase tracking-[0.42em] text-aqua/68">
                  Currency Intelligence Platform
                </p>
                <h1 className="max-w-4xl font-display text-4xl leading-tight text-white sm:text-5xl">
                  AI Exchange Rate forecasting system
                </h1>
                <p className="mx-auto mt-4 max-w-3xl text-base leading-7 text-white/68 sm:text-lg">
                  Monitor USD/KRW market behaviour, surface factor signals, retrain the forecasting model on demand,
                  and explore future exchange-rate scenarios from a single decision-ready dashboard.
                </p>
                <div className="mt-5 flex flex-wrap items-center justify-center gap-3 text-[11px] uppercase tracking-[0.2em] text-white/58">
                  <span className="rounded-full border border-white/12 bg-white/6 px-4 py-2">Historical Tape</span>
                  <span className="rounded-full border border-white/12 bg-white/6 px-4 py-2">Signal Map</span>
                  <span className="rounded-full border border-white/12 bg-white/6 px-4 py-2">Recursive Forecast</span>
                  <span className="rounded-full border border-white/12 bg-white/6 px-4 py-2">FastAPI + React</span>
                </div>
              </div>
            </header>

            {error ? (
              <div className="rounded-2xl border border-rose-300/25 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">
                {error}
              </div>
            ) : null}

            <MetricCards summary={summary} forecastRows={forecastRows} metrics={metrics} />

            <div className="grid gap-6 xl:grid-cols-[minmax(0,1.65fr)_minmax(340px,0.95fr)]">
              <GlassCard className="space-y-6 p-6 md:p-8">
                <div className="flex flex-col gap-5">
                  <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
                    <div>
                      <p className="font-display text-xs uppercase tracking-[0.35em] text-aqua/70">
                        Historical Range
                      </p>
                      <h2 className="mt-2 font-display text-2xl text-white">
                        USD/KRW Daily Movement
                      </h2>
                    </div>
                    <div className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
                      {summary?.model_status === "not_trained" ? (
                        <span className="rounded-full border border-amber-300/25 bg-amber-400/10 px-4 py-2 text-center text-xs uppercase tracking-[0.25em] text-amber-100">
                          Model not trained yet
                        </span>
                      ) : (
                        <span className="rounded-full border border-emerald-300/25 bg-emerald-400/10 px-4 py-2 text-center text-xs uppercase tracking-[0.25em] text-emerald-100">
                          Model trained
                        </span>
                      )}
                      <button
                        className="rounded-2xl border border-white/15 bg-white/8 px-5 py-3 font-display text-sm text-white transition hover:border-white/30 hover:bg-white/14"
                        onClick={() => window.location.reload()}
                      >
                        Refresh Data
                      </button>
                      <button
                        className="rounded-2xl border border-aqua/40 bg-aqua/14 px-5 py-3 font-display text-sm text-aqua transition hover:border-aqua/70 hover:bg-aqua/22 disabled:cursor-not-allowed disabled:opacity-50"
                        onClick={handleTrainModel}
                        disabled={training}
                      >
                        {training ? "Training Model..." : "Train Model"}
                      </button>
                    </div>
                  </div>

                  <DateRangePicker
                    label="History Filter"
                    startDate={historyStartDate}
                    endDate={historyEndDate}
                    onStartDateChange={setHistoryStartDate}
                    onEndDateChange={setHistoryEndDate}
                  />

                  <div className="rounded-3xl border border-white/8 bg-gradient-to-br from-white/10 via-white/6 to-transparent p-4">
                    {loadingHistory ? (
                      <div className="flex h-[360px] items-center justify-center text-white/50">
                        Loading historical data...
                      </div>
                    ) : (
                      <HistoryLineChart rows={historyRows} />
                    )}
                  </div>

                  {loadingHistory ? null : <HistoryMarketBoard rows={historyRows} />}
                </div>
              </GlassCard>

              <GlassCard className="space-y-4 p-6 md:p-8">
                <div>
                  <p className="font-display text-xs uppercase tracking-[0.35em] text-aqua/70">
                    Signal Map
                  </p>
                  <h2 className="mt-2 font-display text-2xl text-white">
                    Factor Signal Distribution
                  </h2>
                  <p className="mt-2 text-sm leading-6 text-white/60">
                    Signal frequency across loaded factor and event labels.
                  </p>
                </div>

                <FactorPieChart rows={factorRows} summaryTable={factorSummaryTable} />
              </GlassCard>
            </div>

            <ForecastPanel
              startDate={forecastStartDate}
              endDate={forecastEndDate}
              onStartDateChange={setForecastStartDate}
              onEndDateChange={setForecastEndDate}
              onForecast={handleForecast}
              rows={forecastRows}
              isLoading={forecasting}
              error={forecastError}
            />

            <GlassCard className="p-5 text-sm leading-7 text-white/54">
              <p>
                {forecastStats
                  ? `Current forecast window average is ${forecastStats.average.toFixed(2)}, with a projected high of ${forecastStats.high.toFixed(2)} and low of ${forecastStats.low.toFixed(2)}.`
                  : "Train the model and run a future range to populate the forecast summary."}
              </p>
              <p className="mt-3">
                Research note: this dashboard is built for analysis, presentation, and prototyping. It is not
                financial advice.
              </p>
            </GlassCard>
          </div>
        </div>
      </div>
    </main>
  );
}
