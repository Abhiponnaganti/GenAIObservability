# Interview Notes

## ClickHouse

ClickHouse fits this project because span data is append heavy and usually queried in aggregate. The dashboard needs fast scans over duration, route, model, status, token counts, and error fields. Percentile queries are also a natural fit.

## OpenTelemetry

OpenTelemetry gives the project a trace and span model instead of a custom log format. GenAI workflows map cleanly to spans such as request, retrieval, document lookup, tool call, model inference, guardrail check, and response.

## Synthetic Data

The synthetic generator keeps the project cheap to run and easy to reset. It creates repeatable traces with realistic structure, token usage, latency spread, and recurring failure patterns. The demo agent exists separately for live instrumentation through the collector path.

## Trace Reconstruction

Spans are stored as flat ClickHouse rows. The backend groups rows by `trace_id`, links children through `parent_span_id`, preserves missing parents as orphan roots, and computes relative timing offsets for the waterfall.

## Cost Attribution

Model spans carry token usage and estimated cost. Analytics aggregate only `span_type = 'llm'` for cost views so request spans do not double count usage. Costs are approximate and come from a local price map.

## Failure Grouping

Failure groups are deterministic. The grouping key uses error type, failing span type, tool, model, route, and rough span sequence. Labels and debug hints are local rules, not model generated analysis.
