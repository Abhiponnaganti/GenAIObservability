export function formatDuration(ms: number): string {
  if (!Number.isFinite(ms)) return "0 ms";
  if (ms >= 1000) return `${(ms / 1000).toFixed(ms >= 10000 ? 1 : 2)} s`;
  return `${Math.round(ms)} ms`;
}

export function formatCost(value: number): string {
  if (!Number.isFinite(value)) return "$0.0000";
  return value >= 1 ? `$${value.toFixed(2)}` : `$${value.toFixed(4)}`;
}

export function formatNumber(value: number): string {
  return Math.round(value || 0).toLocaleString();
}

export function formatCompactNumber(value: number): string {
  const formatter = new Intl.NumberFormat("en", {
    maximumFractionDigits: value >= 1_000_000 ? 1 : 0,
    notation: "compact",
  });
  return formatter.format(value || 0);
}

export function formatCompactCost(value: number): string {
  if (!Number.isFinite(value)) return "$0.00";
  if (value >= 1_000) {
    return `$${formatCompactNumber(value)}`;
  }
  if (value >= 1) return `$${value.toFixed(2)}`;
  return `$${value.toFixed(4)}`;
}

export function formatPercent(value: number): string {
  return `${(value || 0).toFixed(value >= 10 ? 1 : 2)}%`;
}

export function shortTraceId(traceId: string, length = 12): string {
  return traceId.length <= length ? traceId : traceId.slice(0, length);
}

export function formatDateTime(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString();
}
