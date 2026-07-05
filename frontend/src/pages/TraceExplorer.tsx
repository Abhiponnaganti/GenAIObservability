import { AlertTriangle, Copy, RefreshCw, Search } from "lucide-react";
import type { MouseEvent } from "react";
import { useEffect, useState } from "react";

import { fetchTraces, type TraceFilters } from "../api/client";
import type { TraceListItem } from "../types/trace";
import { formatCompactNumber, formatCost, formatDateTime, formatDuration, formatNumber, shortTraceId } from "../utils/format";

type Props = {
  onSelectTrace: (traceId: string) => void;
  refreshKey: number;
};

export default function TraceExplorer({ onSelectTrace, refreshKey }: Props) {
  const [traces, setTraces] = useState<TraceListItem[]>([]);
  const [filters, setFilters] = useState<TraceFilters>({});
  const [limit, setLimit] = useState(150);
  const [traceSearch, setTraceSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setTraces(await fetchTraces(filters, limit));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load traces");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [refreshKey]);

  function updateFilter(key: keyof TraceFilters, value: string) {
    setFilters((current) => ({ ...current, [key]: value || undefined }));
  }

  async function copyTraceId(event: MouseEvent, traceId: string) {
    event.stopPropagation();
    await navigator.clipboard.writeText(traceId);
  }

  const visibleTraces = traceSearch.trim()
    ? traces.filter((trace) => trace.trace_id.includes(traceSearch.trim()))
    : traces;

  return (
    <section className="pageSurface">
      <div className="pageHeader">
        <div>
          <h1>Trace Explorer</h1>
          <p>Browse a capped, fast slice of recent GenAI traces by route, model, status, and failure signature.</p>
        </div>
      </div>

      <div className="filterBar">
        <div className="searchControl">
          <Search size={15} />
          <input placeholder="trace id" value={traceSearch} onChange={(event) => setTraceSearch(event.target.value)} />
        </div>
        <select onChange={(event) => updateFilter("status", event.target.value)} value={filters.status ?? ""}>
          <option value="">Any status</option>
          <option value="OK">OK</option>
          <option value="ERROR">ERROR</option>
        </select>
        <input placeholder="model" value={filters.model ?? ""} onChange={(event) => updateFilter("model", event.target.value)} />
        <input placeholder="route" value={filters.route ?? ""} onChange={(event) => updateFilter("route", event.target.value)} />
        <input placeholder="error type" value={filters.error_type ?? ""} onChange={(event) => updateFilter("error_type", event.target.value)} />
        <select onChange={(event) => updateFilter("sort_by", event.target.value)} value={filters.sort_by ?? "start_time"}>
          <option value="start_time">sort: start</option>
          <option value="duration">sort: duration</option>
          <option value="tokens">sort: tokens</option>
          <option value="cost">sort: cost</option>
        </select>
        <select onChange={(event) => updateFilter("sort_order", event.target.value)} value={filters.sort_order ?? "desc"}>
          <option value="desc">desc</option>
          <option value="asc">asc</option>
        </select>
        <input className="limitInput" type="number" min="1" max="1000" value={limit} onChange={(event) => setLimit(Number(event.target.value) || 150)} />
        <button onClick={load}><RefreshCw size={15} /> Refresh</button>
      </div>

      <div className="panel tablePanel">
        {error && <div className="errorBox">{error}</div>}
        {loading ? (
          <div className="skeletonList">
            <div />
            <div />
            <div />
            <div />
          </div>
        ) : visibleTraces.length === 0 ? (
          <div className="emptyState">
            <AlertTriangle size={18} />
            <div>
              <strong>No traces found</strong>
              <p>Seed demo data with <span className="mono">make seed-rich</span>, use <span className="mono">make seed-large</span> for the 3M+ span demo, or loosen the current filters.</p>
            </div>
          </div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Trace</th>
                <th>Status</th>
                <th>Route</th>
                <th>Model</th>
                <th>Duration</th>
                <th>Spans</th>
                <th>Tokens</th>
                <th>Cost</th>
                <th>Error</th>
                <th>Start</th>
              </tr>
            </thead>
            <tbody>
              {visibleTraces.map((trace) => (
                <tr className={trace.status === "ERROR" ? "errorTraceRow" : ""} key={trace.trace_id} onClick={() => onSelectTrace(trace.trace_id)}>
                  <td>
                    <div className="traceIdCell">
                      <span className="mono">{shortTraceId(trace.trace_id, 16)}</span>
                      <button className="tinyIconButton" title="Copy trace id" onClick={(event) => copyTraceId(event, trace.trace_id)}>
                        <Copy size={13} />
                      </button>
                    </div>
                    <div className="muted">{trace.root_span_name}</div>
                  </td>
                  <td>
                    <span className={`pill ${trace.status === "ERROR" ? "pillBad" : "pillGood"}`}>{trace.status}</span>
                  </td>
                  <td>{trace.route}</td>
                  <td>{trace.model}</td>
                  <td>{formatDuration(trace.duration_ms)}</td>
                  <td>{formatNumber(trace.span_count)}</td>
                  <td>{formatCompactNumber(trace.total_tokens)}</td>
                  <td>{formatCost(trace.estimated_cost_usd)}</td>
                  <td>{trace.error_type || "-"}</td>
                  <td>{formatDateTime(trace.start_time)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
