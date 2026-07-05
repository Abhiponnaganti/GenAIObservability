import type { SpanNode } from "../types/trace";
import { formatDuration } from "../utils/format";

type Props = {
  spans: SpanNode[];
  traceDurationMs: number;
  onSelect?: (span: SpanNode) => void;
  selectedSpanId?: string;
};

const typeClass: Record<string, string> = {
  request: "barRequest",
  retrieval: "barRetrieval",
  document_lookup: "barLookup",
  tool: "barTool",
  llm: "barModel",
  guardrail: "barGuardrail",
  response: "barResponse"
};

export default function TraceWaterfall({ spans, traceDurationMs, onSelect, selectedSpanId }: Props) {
  const duration = Math.max(traceDurationMs, 1);
  return (
    <div className="panel">
      <div className="panelHeader">
        <h2>Span Waterfall</h2>
        <span>{formatDuration(duration)}</span>
      </div>
      <div className="waterfall">
        <div className="waterfallScale">
          <span>0 ms</span>
          <span>{formatDuration(duration / 2)}</span>
          <span>{formatDuration(duration)}</span>
        </div>
        {spans.map((span) => {
          const left = Math.max(0, (span.relative_start_ms / duration) * 100);
          const width = Math.min(100 - left, Math.max(1.2, (span.duration_ms / duration) * 100));
          const classes = ["waterfallBar", typeClass[span.span_type] ?? "barDefault"];
          if (span.status_code === "ERROR") classes.push("barError");
          return (
            <button
              className={`waterfallRow ${selectedSpanId === span.span_id ? "selectedWaterfallRow" : ""}`}
              key={span.span_id}
              onClick={() => onSelect?.(span)}
            >
              <div className="waterfallName" style={{ paddingLeft: `${span.depth * 16}px` }}>
                <span className={`statusDot ${span.status_code === "ERROR" ? "bad" : "good"}`} />
                {span.name}
                {span.has_missing_parent && <span className="tag">orphan</span>}
              </div>
              <div className="waterfallTrack">
                <div className={classes.join(" ")} style={{ left: `${left}%`, width: `${width}%` }}>
                  <span>{span.span_type}</span>
                </div>
              </div>
              <div className="waterfallDuration">
                {formatDuration(span.relative_start_ms)} +{formatDuration(span.duration_ms)}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
