import { AlertTriangle } from "lucide-react";

import type { SpanNode } from "../types/trace";

type Props = {
  nodes: SpanNode[];
  depth?: number;
  onSelect: (span: SpanNode) => void;
  selectedSpanId?: string;
};

export default function SpanTree({ nodes, depth = 0, onSelect, selectedSpanId }: Props) {
  return (
    <div className={depth === 0 ? "spanTree" : ""}>
      {nodes.map((node) => (
        <div key={node.span_id}>
          <button
            className={`spanTreeNode ${selectedSpanId === node.span_id ? "selected" : ""}`}
            style={{ paddingLeft: `${12 + depth * 18}px` }}
            onClick={() => onSelect(node)}
          >
            <span className={`statusDot ${node.status_code === "ERROR" ? "bad" : "good"}`} />
            <span className="spanNodeName">{node.name}</span>
            <span className="muted">{node.span_type}</span>
            <span className="spanNodeDuration">{Math.round(node.duration_ms)} ms</span>
            {node.status_code === "ERROR" && <AlertTriangle size={14} />}
          </button>
          {node.children.length > 0 && (
            <SpanTree nodes={node.children} depth={depth + 1} onSelect={onSelect} selectedSpanId={selectedSpanId} />
          )}
        </div>
      ))}
    </div>
  );
}
