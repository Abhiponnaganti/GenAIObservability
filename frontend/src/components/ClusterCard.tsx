import { AlertTriangle, ExternalLink } from "lucide-react";

import type { FailureCluster } from "../types/trace";
import { formatNumber, formatPercent, shortTraceId } from "../utils/format";

export default function ClusterCard({ cluster, onTraceClick }: { cluster: FailureCluster; onTraceClick: (traceId: string) => void }) {
  const priorityClass = cluster.percentage >= 5 || cluster.count >= 10 ? "highPriorityCluster" : "";

  return (
    <article className={`clusterCard ${priorityClass}`}>
      <div className="clusterTop">
        <div>
          <h3>{cluster.label}</h3>
          <p>{cluster.common_failure_summary}</p>
        </div>
        <div className="clusterCount">
          <strong>{formatNumber(cluster.count)}</strong>
          <span>{formatPercent(cluster.percentage)}</span>
        </div>
      </div>
      <div className="tagRow">
        <span className="tag errorTag">
          <AlertTriangle size={13} />
          {cluster.error_type}
        </span>
        <span className="tag">tool: {cluster.affected_tool}</span>
        <span className="tag">model: {cluster.affected_model}</span>
        <span className="tag">route: {cluster.affected_route}</span>
      </div>
      <p className="debugHint">{cluster.suggested_debug_hint}</p>
      <p className="sequence">{cluster.rough_span_sequence || "No sequence captured"}</p>
      <div className="exampleTraces">
        {cluster.example_trace_ids.map((traceId) => (
          <button key={traceId} onClick={() => onTraceClick(traceId)}>
            {shortTraceId(traceId)}
            <ExternalLink size={12} />
          </button>
        ))}
      </div>
    </article>
  );
}
