import { AlertTriangle, ArrowLeft } from "lucide-react";
import { useEffect, useState } from "react";

import { fetchTrace } from "../api/client";
import SpanTree from "../components/SpanTree";
import TraceWaterfall from "../components/TraceWaterfall";
import type { SpanNode, TraceDetail as TraceDetailType } from "../types/trace";
import { formatCompactNumber, formatCost, formatDateTime, formatDuration, formatNumber, shortTraceId } from "../utils/format";

type Props = {
  traceId: string;
  onBack: () => void;
};

export default function TraceDetail({ traceId, onBack }: Props) {
  const [trace, setTrace] = useState<TraceDetailType | null>(null);
  const [selectedSpan, setSelectedSpan] = useState<SpanNode | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setTrace(null);
    setError("");
    fetchTrace(traceId)
      .then((data) => {
        setTrace(data);
        setSelectedSpan(data.spans[0] ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load trace"));
  }, [traceId]);

  if (error) {
    return (
      <section>
        <button className="linkButton" onClick={onBack}>
          <ArrowLeft size={16} /> Back
        </button>
        <div className="errorBox">{error}</div>
      </section>
    );
  }

  if (!trace) {
    return (
      <section className="pageSurface">
        <div className="skeletonList">
          <div />
          <div />
          <div />
          <div />
        </div>
      </section>
    );
  }

  const summary = trace.summary;
  const failedSpans = trace.spans.filter((span) => span.status_code === "ERROR");

  return (
    <section className="pageSurface">
      <button className="linkButton" onClick={onBack}>
        <ArrowLeft size={16} /> Back
      </button>
      <div className="pageHeader detailHeader">
        <div>
          <h1>{summary.root_span_name}</h1>
          <p><span className="mono">{shortTraceId(summary.trace_id, 18)}</span> <span className="muted">started {formatDateTime(summary.start_time)}</span></p>
        </div>
        <span className={`pill ${summary.status === "ERROR" ? "pillBad" : "pillGood"}`}>{summary.status}</span>
      </div>

      <div className="metricGrid">
        <div className="metric"><span>Total duration</span><strong>{formatDuration(summary.total_duration_ms)}</strong></div>
        <div className="metric"><span>Spans</span><strong>{formatNumber(summary.span_count)}</strong></div>
        <div className="metric"><span>Failed spans</span><strong className={summary.failed_span_count ? "metricBad" : ""}>{formatNumber(summary.failed_span_count)}</strong></div>
        <div className="metric"><span>Total tokens</span><strong>{formatCompactNumber(summary.total_tokens)}</strong></div>
        <div className="metric"><span>Estimated cost</span><strong>{formatCost(summary.estimated_cost_usd)}</strong></div>
        <div className="metric"><span>Route</span><strong>{summary.route}</strong></div>
        <div className="metric"><span>Model</span><strong>{summary.model}</strong></div>
        <div className="metric"><span>Max depth</span><strong>{summary.max_depth}</strong></div>
        <div className="metric"><span>Critical path</span><strong>{formatDuration(summary.critical_path_duration_ms)}</strong></div>
      </div>

      {failedSpans.length > 0 && (
        <div className="panel errorPanel">
          <div className="panelHeader">
            <h2><AlertTriangle size={16} /> Errors</h2>
            <span>{failedSpans.length} failed span{failedSpans.length === 1 ? "" : "s"}</span>
          </div>
          <div className="errorList">
            {failedSpans.map((span) => (
              <button key={span.span_id} onClick={() => setSelectedSpan(span)}>
                <span className="pill pillBad">{span.error_type || "ERROR"}</span>
                <strong>{span.name}</strong>
                <span>{span.error_message || span.status_message || "Open span details for attributes."}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <TraceWaterfall
        spans={trace.spans}
        traceDurationMs={summary.total_duration_ms}
        onSelect={setSelectedSpan}
        selectedSpanId={selectedSpan?.span_id}
      />

      <div className="splitGrid">
        <div className="panel">
          <div className="panelHeader">
            <h2>Span Tree</h2>
          </div>
          <SpanTree nodes={trace.span_tree} onSelect={setSelectedSpan} selectedSpanId={selectedSpan?.span_id} />
        </div>

        <div className="panel">
          <div className="panelHeader">
            <h2>Span Details</h2>
          </div>
          {selectedSpan ? (
            <div className="details">
              <dl>
                <dt>Name</dt><dd>{selectedSpan.name}</dd>
                <dt>Type</dt><dd><span className="tag">{selectedSpan.span_type}</span></dd>
                <dt>Status</dt><dd><span className={`pill ${selectedSpan.status_code === "ERROR" ? "pillBad" : "pillGood"}`}>{selectedSpan.status_code}</span></dd>
                <dt>Duration</dt><dd>{formatDuration(selectedSpan.duration_ms)}</dd>
                <dt>Relative</dt><dd>{formatDuration(selectedSpan.relative_start_ms)} to {formatDuration(selectedSpan.relative_end_ms)}</dd>
                <dt>Model</dt><dd>{selectedSpan.gen_ai_request_model || selectedSpan.gen_ai_response_model || "-"}</dd>
                <dt>Tool</dt><dd>{selectedSpan.tool_name || "-"}</dd>
                <dt>Prompt</dt><dd>{selectedSpan.prompt_template || "-"}</dd>
                <dt>Tokens</dt><dd>{formatCompactNumber(selectedSpan.total_tokens)}</dd>
                <dt>Cost</dt><dd>{formatCost(selectedSpan.estimated_cost_usd)}</dd>
                <dt>Error type</dt><dd>{selectedSpan.error_type || "-"}</dd>
                <dt>Error</dt><dd>{selectedSpan.error_message || "-"}</dd>
              </dl>
              <pre>{JSON.stringify(selectedSpan.attributes, null, 2)}</pre>
            </div>
          ) : (
            <div className="emptyState">Select a span.</div>
          )}
        </div>
      </div>
    </section>
  );
}
