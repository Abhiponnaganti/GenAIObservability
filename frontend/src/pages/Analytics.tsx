import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { fetchCost, fetchErrors, fetchLatency } from "../api/client";
import CostChart from "../components/CostChart";
import LatencyChart from "../components/LatencyChart";
import type { CostPoint, ErrorPoint, LatencyPoint } from "../types/trace";
import { formatCompactNumber, formatCost, formatDuration, formatNumber } from "../utils/format";

type Props = {
  refreshKey: number;
};

type SectionState<T> = {
  data: T[];
  loading: boolean;
  error: string;
};

const emptyLatency: SectionState<LatencyPoint> = { data: [], loading: false, error: "" };
const emptyCost: SectionState<CostPoint> = { data: [], loading: false, error: "" };
const emptyErrors: SectionState<ErrorPoint> = { data: [], loading: false, error: "" };

function SectionError({ message }: { message: string }) {
  if (!message) return null;
  return <div className="sectionError">{message}</div>;
}

function SectionLoading() {
  return (
    <div className="skeletonList compact">
      <div />
      <div />
      <div />
    </div>
  );
}

export default function Analytics({ refreshKey }: Props) {
  const [latencyGroup, setLatencyGroup] = useState("span_type");
  const [costGroup, setCostGroup] = useState("gen_ai_request_model");
  const [errorGroup, setErrorGroup] = useState("error_type");
  const [latency, setLatency] = useState<SectionState<LatencyPoint>>(emptyLatency);
  const [cost, setCost] = useState<SectionState<CostPoint>>(emptyCost);
  const [errors, setErrors] = useState<SectionState<ErrorPoint>>(emptyErrors);

  function loadLatency() {
    setLatency((current) => ({ ...current, loading: true, error: "" }));
    void fetchLatency(latencyGroup)
      .then((data) => setLatency({ data, loading: false, error: "" }))
      .catch((err) => setLatency({ data: [], loading: false, error: err instanceof Error ? err.message : "Unable to load latency data" }));
  }

  function loadCost() {
    setCost((current) => ({ ...current, loading: true, error: "" }));
    void fetchCost(costGroup)
      .then((data) => setCost({ data, loading: false, error: "" }))
      .catch((err) => setCost({ data: [], loading: false, error: err instanceof Error ? err.message : "Unable to load cost data" }));
  }

  function loadErrors() {
    setErrors((current) => ({ ...current, loading: true, error: "" }));
    void fetchErrors(errorGroup)
      .then((data) => setErrors({ data, loading: false, error: "" }))
      .catch((err) => setErrors({ data: [], loading: false, error: err instanceof Error ? err.message : "Unable to load error data" }));
  }

  useEffect(loadLatency, [latencyGroup, refreshKey]);
  useEffect(loadCost, [costGroup, refreshKey]);
  useEffect(loadErrors, [errorGroup, refreshKey]);

  const totalTokens = cost.data.reduce((sum, row) => sum + row.total_tokens, 0);
  const totalCost = cost.data.reduce((sum, row) => sum + row.estimated_cost_usd, 0);
  const topCostModel = cost.data[0]?.group ?? "-";

  return (
    <section className="pageSurface">
      <div className="pageHeader">
        <div>
          <h1>Analytics</h1>
          <p>Latency percentiles, token burn, cost allocation, and failure trends from span-level telemetry.</p>
        </div>
      </div>

      <div className="analyticsKpis">
        <div><span>Token usage</span><strong>{formatCompactNumber(totalTokens)}</strong><small>visible cost grouping</small></div>
        <div><span>Estimated cost</span><strong>{formatCost(totalCost)}</strong><small>model spans only</small></div>
        <div><span>Top spend dimension</span><strong>{topCostModel}</strong><small>by selected grouping</small></div>
      </div>

      <div className="panel">
        <div className="panelHeader">
          <div>
            <h2>Latency Percentiles</h2>
            <p>Sorts groups by p95 latency to surface slow components.</p>
          </div>
          <div className="panelActions">
            <select value={latencyGroup} onChange={(event) => setLatencyGroup(event.target.value)}>
              <option value="span_type">span type</option>
              <option value="model">model</option>
              <option value="route">route</option>
              <option value="tool_name">tool</option>
            </select>
            <button className="tinyIconButton" onClick={loadLatency} title="Refresh latency"><RefreshCw size={13} /></button>
          </div>
        </div>
        <SectionError message={latency.error} />
        {latency.loading ? <SectionLoading /> : <LatencyChart data={latency.data} />}
      </div>

      <div className="twoColumn">
        <div className="panel">
          <div className="panelHeader">
            <div>
              <h2>Cost by Model</h2>
              <p>Estimated LLM spend and token mix.</p>
            </div>
            <div className="panelActions">
              <select value={costGroup} onChange={(event) => setCostGroup(event.target.value)}>
                <option value="gen_ai_request_model">model</option>
                <option value="route">route</option>
                <option value="prompt_template">prompt</option>
                <option value="user_id">user</option>
                <option value="day">day</option>
              </select>
              <button className="tinyIconButton" onClick={loadCost} title="Refresh cost"><RefreshCw size={13} /></button>
            </div>
          </div>
          <SectionError message={cost.error} />
          {cost.loading ? <SectionLoading /> : <CostChart data={cost.data} />}
        </div>

        <div className="panel">
          <div className="panelHeader">
            <div>
              <h2>Error Breakdown</h2>
              <p>Failed traces grouped by the selected dimension.</p>
            </div>
            <div className="panelActions">
              <select value={errorGroup} onChange={(event) => setErrorGroup(event.target.value)}>
                <option value="error_type">error type</option>
                <option value="tool_name">tool</option>
                <option value="route">route</option>
                <option value="gen_ai_request_model">model</option>
              </select>
              <button className="tinyIconButton" onClick={loadErrors} title="Refresh errors"><RefreshCw size={13} /></button>
            </div>
          </div>
          <SectionError message={errors.error} />
          {errors.loading ? (
            <SectionLoading />
          ) : (
            <div className="chartBox">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={errors.data.slice(0, 12)} margin={{ top: 16, right: 12, left: 0, bottom: 60 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#20304a" />
                  <XAxis dataKey="group" angle={-32} textAnchor="end" interval={0} height={76} tick={{ fill: "#8ea0bd", fontSize: 12 }} />
                  <YAxis tick={{ fill: "#8ea0bd", fontSize: 12 }} />
                  <Tooltip contentStyle={{ background: "#101827", border: "1px solid #263852", color: "#e6edf7" }} />
                  <Bar dataKey="affected_traces" fill="#ef4444" name="affected traces" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="error_count" fill="#f59e0b" name="error count" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="threeColumn">
        <div className="panel tablePanel">
          <div className="panelHeader"><h2>Latency Table</h2></div>
          <table>
            <thead><tr><th>Group</th><th>Count</th><th>p50</th><th>p95</th><th>p99</th><th>Max</th></tr></thead>
            <tbody>
              {latency.data.slice(0, 10).map((row) => (
                <tr key={row.group}>
                  <td>{row.group}</td><td>{formatNumber(row.count)}</td><td>{formatDuration(row.p50_ms)}</td><td>{formatDuration(row.p95_ms)}</td><td>{formatDuration(row.p99_ms)}</td><td>{formatDuration(row.max_ms)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="panel tablePanel">
          <div className="panelHeader"><h2>Cost Table</h2></div>
          <table>
            <thead><tr><th>Group</th><th>Traces</th><th>Input</th><th>Output</th><th>Cost</th></tr></thead>
            <tbody>
              {cost.data.slice(0, 10).map((row) => (
                <tr key={row.group}>
                  <td>{row.group}</td><td>{formatNumber(row.trace_count)}</td><td>{formatCompactNumber(row.total_input_tokens)}</td><td>{formatCompactNumber(row.total_output_tokens)}</td><td>{formatCost(row.estimated_cost_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="panel tablePanel">
          <div className="panelHeader"><h2>Error Table</h2></div>
          <table>
            <thead><tr><th>Group</th><th>Errors</th><th>Traces</th><th>%</th></tr></thead>
            <tbody>
              {errors.data.slice(0, 10).map((row) => (
                <tr key={row.group}>
                  <td>{row.group}</td><td>{formatNumber(row.error_count)}</td><td>{formatNumber(row.affected_traces)}</td><td>{row.percentage_of_failures.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
