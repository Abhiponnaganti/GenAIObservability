import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { LatencyPoint } from "../types/trace";

export default function LatencyChart({ data }: { data: LatencyPoint[] }) {
  if (data.length === 0) return <div className="emptyState">No latency data available.</div>;

  return (
    <div className="chartBox">
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data.slice(0, 12)} margin={{ top: 16, right: 12, left: 0, bottom: 54 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#20304a" />
          <XAxis dataKey="group" angle={-32} textAnchor="end" interval={0} height={70} tick={{ fill: "#8ea0bd", fontSize: 12 }} />
          <YAxis tick={{ fill: "#8ea0bd", fontSize: 12 }} />
          <Tooltip contentStyle={{ background: "#101827", border: "1px solid #263852", color: "#e6edf7" }} />
          <Bar dataKey="p50_ms" fill="#38bdf8" name="p50" radius={[4, 4, 0, 0]} />
          <Bar dataKey="p95_ms" fill="#f59e0b" name="p95" radius={[4, 4, 0, 0]} />
          <Bar dataKey="p99_ms" fill="#a78bfa" name="p99" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
