import type {
  CostPoint,
  ErrorPoint,
  FailureCluster,
  HealthStatus,
  LatencyPoint,
  StatsSummary,
  TraceDetail,
  TraceListItem,
} from "../types/trace";

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL;
const API_BASE_URL =
  configuredApiBaseUrl && configuredApiBaseUrl.trim()
    ? configuredApiBaseUrl
    : `${window.location.protocol}//${window.location.hostname || "localhost"}:8000`;

async function getJson<T>(path: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`);
  } catch {
    throw new Error(`Backend unreachable at ${API_BASE_URL}. Start the stack with docker compose up --build, then seed demo data.`);
  }
  if (!response.ok) {
    throw new Error(`API request failed for ${path}: ${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export type TraceFilters = {
  status?: string;
  model?: string;
  route?: string;
  error_type?: string;
  user_id?: string;
  session_id?: string;
  sort_by?: string;
  sort_order?: string;
};

export function fetchTraces(filters: TraceFilters, limit = 100): Promise<TraceListItem[]> {
  const params = new URLSearchParams({ limit: String(limit) });
  Object.entries(filters).forEach(([key, value]) => {
    if (value) params.set(key, value);
  });
  return getJson<TraceListItem[]>(`/api/traces?${params.toString()}`);
}

export function fetchTrace(traceId: string): Promise<TraceDetail> {
  return getJson<TraceDetail>(`/api/traces/${traceId}`);
}

export function fetchLatency(groupBy = "span_type"): Promise<LatencyPoint[]> {
  return getJson<LatencyPoint[]>(`/api/analytics/latency?group_by=${groupBy}`);
}

export function fetchCost(groupBy = "gen_ai_request_model"): Promise<CostPoint[]> {
  return getJson<CostPoint[]>(`/api/analytics/cost?group_by=${groupBy}`);
}

export function fetchErrors(groupBy = "error_type"): Promise<ErrorPoint[]> {
  return getJson<ErrorPoint[]>(`/api/analytics/errors?group_by=${groupBy}`);
}

export function fetchFailureClusters(): Promise<FailureCluster[]> {
  return getJson<FailureCluster[]>("/api/clusters/failures");
}

export function fetchStatsSummary(): Promise<StatsSummary> {
  return getJson<StatsSummary>("/api/stats/summary");
}

export function fetchHealth(): Promise<HealthStatus> {
  return getJson<HealthStatus>("/health");
}
