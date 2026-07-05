import { Activity, BarChart3, CircleDot, Database, GitBranch, ListTree, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";

import { fetchHealth, fetchStatsSummary } from "./api/client";
import Analytics from "./pages/Analytics";
import FailureClusters from "./pages/FailureClusters";
import TraceDetail from "./pages/TraceDetail";
import TraceExplorer from "./pages/TraceExplorer";
import type { HealthStatus, StatsSummary } from "./types/trace";
import { formatCompactCost, formatCompactNumber, formatDuration, formatPercent } from "./utils/format";

type View = "traces" | "analytics" | "clusters" | "detail";

export default function App() {
  const [view, setView] = useState<View>("traces");
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [summary, setSummary] = useState<StatsSummary | null>(null);
  const [shellError, setShellError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [lastRefreshed, setLastRefreshed] = useState<Date | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  function openTrace(traceId: string) {
    setSelectedTraceId(traceId);
    setView("detail");
  }

  async function refreshShell() {
    setRefreshing(true);
    setShellError("");
    try {
      const [nextHealth, nextSummary] = await Promise.all([fetchHealth(), fetchStatsSummary()]);
      setHealth(nextHealth);
      setSummary(nextSummary);
      setLastRefreshed(new Date());
    } catch (err) {
      setShellError(err instanceof Error ? err.message : "Unable to reach backend");
    } finally {
      setRefreshing(false);
    }
  }

  function refreshAll() {
    setRefreshKey((current) => current + 1);
    void refreshShell();
  }

  useEffect(() => {
    void refreshShell();
  }, []);

  const healthOk = health?.status === "ok";

  return (
    <div className="appShell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brandIcon">
            <CircleDot size={18} />
            <Activity size={15} />
          </div>
          <div>
            <strong>GenAI Observability Platform</strong>
            <span>Trace analytics</span>
          </div>
        </div>
        <nav>
          <button className={view === "traces" ? "active" : ""} onClick={() => setView("traces")}>
            <ListTree size={18} /> Trace Explorer
          </button>
          <button className={view === "analytics" ? "active" : ""} onClick={() => setView("analytics")}>
            <BarChart3 size={18} /> Analytics
          </button>
          <button className={view === "clusters" ? "active" : ""} onClick={() => setView("clusters")}>
            <GitBranch size={18} /> Failure Groups
          </button>
        </nav>
        <div className="sidebarFoot">
          <Database size={16} />
          <span>{health?.database ?? "genai_observability"}</span>
        </div>
      </aside>

      <main>
        <div className="contentFrame">
          <header className="topbar">
            <div>
              <div className="eyebrow">Local observability dashboard</div>
              <p className="topbarTitle">ClickHouse-backed analytics for OpenTelemetry-style GenAI traces.</p>
            </div>
            <div className="topbarMeta">
              <span className={`healthBadge ${healthOk ? "healthy" : "degraded"}`}>
                <span className="statusDot" />
                {healthOk ? "ClickHouse connected" : "Backend degraded"}
              </span>
              {lastRefreshed && <span className="lastRefresh">Updated {lastRefreshed.toLocaleTimeString()}</span>}
              <button className={`iconButton ${refreshing ? "isSpinning" : ""}`} onClick={refreshAll} title="Refresh dashboard" disabled={refreshing}>
                <RefreshCw size={17} />
              </button>
            </div>
          </header>

          {shellError && (
            <div className="errorBox commandState">
              <strong>Backend unavailable</strong>
              <p>{shellError}</p>
              <code>docker compose up --build</code>
            </div>
          )}

          <div className="summaryStrip">
            <div><span>Total spans</span><strong>{summary ? formatCompactNumber(summary.total_spans) : "-"}</strong><small>raw span rows</small></div>
            <div><span>Total traces</span><strong>{summary ? formatCompactNumber(summary.total_traces) : "-"}</strong><small>backend aggregate</small></div>
            <div><span>Error rate</span><strong className={summary && summary.error_rate > 5 ? "metricBad" : ""}>{summary ? formatPercent(summary.error_rate) : "-"}</strong><small>{summary ? `${formatCompactNumber(summary.failed_traces)} failed` : "failed traces"}</small></div>
            <div><span>p95 trace</span><strong>{summary ? formatDuration(summary.p95_trace_duration_ms) : "-"}</strong><small>duration percentile</small></div>
            <div><span>Est. cost</span><strong>{summary ? formatCompactCost(summary.estimated_cost_usd) : "-"}</strong><small>model span estimate</small></div>
            <div><span>Models / routes</span><strong>{summary ? `${summary.models_count} / ${summary.routes_count}` : "-"}</strong><small>active dimensions</small></div>
          </div>

          <div className="pageTransition">
            {view === "traces" && <TraceExplorer onSelectTrace={openTrace} refreshKey={refreshKey} />}
            {view === "analytics" && <Analytics refreshKey={refreshKey} />}
            {view === "clusters" && <FailureClusters onSelectTrace={openTrace} refreshKey={refreshKey} summary={summary} />}
            {view === "detail" && selectedTraceId && <TraceDetail traceId={selectedTraceId} onBack={() => setView("traces")} />}
          </div>
        </div>
      </main>
    </div>
  );
}
