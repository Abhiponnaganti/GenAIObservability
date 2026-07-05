import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { CostPoint } from "../types/trace";

export default function CostChart({ data }: { data: CostPoint[] }) {
  if (data.length === 0) return <div className="emptyState">No cost data available.</div>;

  return (
    <div className="chartBox">
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data.slice(0, 12)} margin={{ top: 16, right: 12, left: 0, bottom: 54 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#20304a" />
          <XAxis dataKey="group" angle={-32} textAnchor="end" interval={0} height={70} tick={{ fill: "#8ea0bd", fontSize: 12 }} />
          <YAxis yAxisId="cost" tick={{ fill: "#8ea0bd", fontSize: 12 }} />
          <YAxis yAxisId="tokens" orientation="right" tick={{ fill: "#8ea0bd", fontSize: 12 }} />
          <Tooltip contentStyle={{ background: "#101827", border: "1px solid #263852", color: "#e6edf7" }} />
          <Bar yAxisId="cost" dataKey="estimated_cost_usd" fill="#22c55e" name="cost usd" radius={[4, 4, 0, 0]} />
          <Bar yAxisId="tokens" dataKey="total_tokens" fill="#38bdf8" name="tokens" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
