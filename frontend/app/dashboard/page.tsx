"use client";

import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { AppShell } from "@/components/app-shell";
import { MetricCard } from "@/components/dashboard/metric-card";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, Td, Th } from "@/components/ui/table";
import { api } from "@/lib/api";

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({ queryKey: ["dashboard"], queryFn: api.dashboard });

  const chartData = data
    ? [
        { name: "Signals", value: data.total_signals },
        { name: "Valid", value: data.valid_signals },
        { name: "Rejected", value: data.rejected_signals },
        { name: "Duplicate", value: data.duplicate_signals },
        { name: "Trades", value: data.copied_trades },
        { name: "Failed", value: data.failed_executions }
      ]
    : [];

  return (
    <AppShell>
      <PageHeader title="Dashboard" description="Operational view of signal ingestion, validation, and mock execution." />
      {isLoading ? <p className="text-sm text-muted-foreground">Loading dashboard...</p> : null}
      {error ? <p className="text-sm text-red-600">{error.message}</p> : null}
      {data ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Total signals" value={data.total_signals} />
            <MetricCard label="Valid signals" value={data.valid_signals} />
            <MetricCard label="Rejected signals" value={data.rejected_signals} />
            <MetricCard label="Duplicate signals" value={data.duplicate_signals} />
            <MetricCard label="Copied trades" value={data.copied_trades} />
            <MetricCard label="Failed executions" value={data.failed_executions} />
            <MetricCard label="p50 internal latency" value={formatMs(data.p50_internal_latency_ms)} />
            <MetricCard label="p95 internal latency" value={formatMs(data.p95_internal_latency_ms)} />
            <MetricCard label="p99 internal latency" value={formatMs(data.p99_internal_latency_ms)} />
            <MetricCard label="Slowest today" value={formatMs(data.slowest_signal_today?.total_internal_latency_ms ?? null)} />
            <MetricCard label="Copying status" value={data.copying_enabled ? "Active" : "Paused"} />
            <MetricCard label="Execution mode" value={data.execution_mode} />
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Activity Metrics</CardTitle>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="name" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#16809b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
          <div className="grid gap-6 xl:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Latest Signals</CardTitle>
              </CardHeader>
              <CardContent>
                <Table>
                  <thead>
                    <tr><Th>Time</Th><Th>Message</Th><Th>Symbol</Th><Th>Latency</Th><Th>Status</Th></tr>
                  </thead>
                  <tbody>
                    {data.latest_signals.map((signal) => (
                      <tr key={signal.id}>
                        <Td>{new Date(signal.created_at).toLocaleString()}</Td>
                        <Td className="max-w-xs truncate">{signal.raw_text}</Td>
                        <Td>{signal.symbol || "-"}</Td>
                        <Td>{formatMs(signal.total_internal_latency_ms)}</Td>
                        <Td><StatusBadge status={signal.status} /></Td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Latest Trades</CardTitle>
              </CardHeader>
              <CardContent>
                <Table>
                  <thead>
                    <tr><Th>Time</Th><Th>Symbol</Th><Th>Lot</Th><Th>Status</Th></tr>
                  </thead>
                  <tbody>
                    {data.latest_trades.map((trade) => (
                      <tr key={trade.id}>
                        <Td>{new Date(trade.created_at).toLocaleString()}</Td>
                        <Td>{trade.symbol}</Td>
                        <Td>{trade.lot_size}</Td>
                        <Td><StatusBadge status={trade.status} /></Td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </CardContent>
            </Card>
          </div>
        </div>
      ) : null}
    </AppShell>
  );
}

function formatMs(value?: number | null) {
  return typeof value === "number" ? `${value.toFixed(2)}ms` : "-";
}
