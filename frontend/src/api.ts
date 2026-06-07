export type SummaryResponse = {
  total_rows: number;
  start_date: string;
  end_date: string;
  latest_rate: number;
  latest_change: number | null;
  latest_direction: string;
  model_status: "trained" | "not_trained";
};

export type HistoryRow = {
  date: string;
  rate: number;
  change: number | null;
  direction: string;
  factor_tags: string;
  factor_summary: string;
};

export type HistoryResponse = {
  rows: HistoryRow[];
};

export type FactorDistributionRow = {
  category: string;
  count: number;
  percentage: number;
};

export type FactorsResponse = {
  distribution: FactorDistributionRow[];
  summary_table: {
    category_priority_breakdown: Array<{
      category: string;
      importance: string;
      factor_count: number;
    }>;
    priority_overview: Array<{
      level: string;
      feature_count: number;
    }>;
  };
};

export type MetricsPayload = {
  model_status: "trained" | "not_trained";
  metrics: {
    trained_at: string;
    window_size: number;
    feature_count: number;
    residual_std: number;
    validation_metrics: Record<string, number>;
    test_metrics: Record<string, number>;
    predictions_csv: string;
  } | null;
};

export type ForecastRow = {
  date: string;
  predicted_rate: number;
  predicted_change: number;
  predicted_direction: string;
  confidence_band_low: number;
  confidence_band_high: number;
};

export type ForecastResponse = {
  rows: ForecastRow[];
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const data = await response.json();
      message = data.detail ?? message;
    } catch {
      message = await response.text();
    }
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export const getSummary = () => request<SummaryResponse>("/api/summary");
export const getHistory = (startDate?: string, endDate?: string) => {
  const search = new URLSearchParams();
  if (startDate) search.set("start_date", startDate);
  if (endDate) search.set("end_date", endDate);
  return request<HistoryResponse>(`/api/history?${search.toString()}`);
};
export const getFactors = (startDate?: string, endDate?: string) => {
  const search = new URLSearchParams();
  if (startDate) search.set("start_date", startDate);
  if (endDate) search.set("end_date", endDate);
  return request<FactorsResponse>(`/api/factors?${search.toString()}`);
};
export const trainModel = () =>
  request<{ status: string; metrics: MetricsPayload["metrics"] }>("/api/train", {
    method: "POST",
  });
export const getMetrics = () => request<MetricsPayload>("/api/metrics");
export const forecastUsdKrw = (startDate: string, endDate: string) =>
  request<ForecastResponse>("/api/forecast", {
    method: "POST",
    body: JSON.stringify({ start_date: startDate, end_date: endDate }),
  });
