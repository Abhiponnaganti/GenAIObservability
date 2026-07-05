import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";

import { fetchFailureClusters } from "../api/client";
import ClusterCard from "../components/ClusterCard";
import type { FailureCluster, StatsSummary } from "../types/trace";
import { formatCompactNumber, formatPercent } from "../utils/format";

export default function FailureClusters({
  onSelectTrace,
  refreshKey,
  summary,
}: {
  onSelectTrace: (traceId: string) => void;
  refreshKey: number;
  summary: StatsSummary | null;
}) {
  const [clusters, setClusters] = useState<FailureCluster[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function load() {
    setLoading(true);
    setError("");
    void fetchFailureClusters()
      .then(setClusters)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load clusters"))
      .finally(() => setLoading(false));
  }

  useEffect(load, [refreshKey]);

  return (
    <section className="pageSurface">
      <div className="pageHeader">
        <div>
          <h1>Failure Groups</h1>
          <p>Deterministic grouping for recurring GenAI failures by error type, component, route, model, and span sequence.</p>
        </div>
        <button className="iconButton" onClick={load} title="Refresh failure groups"><RefreshCw size={18} /></button>
      </div>
      <div className="failureSummary">
        <div>
          <span>Clusters</span>
          <strong>{clusters.length || "-"}</strong>
        </div>
        <div>
          <span>Failed traces</span>
          <strong>{summary ? formatCompactNumber(summary.failed_traces) : "-"}</strong>
        </div>
        <div>
          <span>Observed failure rate</span>
          <strong className={summary && summary.error_rate > 5 ? "metricBad" : ""}>{summary ? formatPercent(summary.error_rate) : "-"}</strong>
        </div>
      </div>
      {error && <div className="errorBox">{error}</div>}
      {loading ? (
        <div className="skeletonList">
          <div />
          <div />
          <div />
        </div>
      ) : clusters.length === 0 ? (
        <div className="emptyState">
          <strong>No failure groups yet</strong>
          <p>Seed with <span className="mono">make seed-rich</span> and open a failed trace from the explorer.</p>
        </div>
      ) : (
        <div className="clusterGrid">
          {clusters.map((cluster) => (
            <ClusterCard key={cluster.cluster_id} cluster={cluster} onTraceClick={onSelectTrace} />
          ))}
        </div>
      )}
    </section>
  );
}
