"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Search } from "lucide-react";
import { useMemo, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, Td, Th } from "@/components/ui/table";
import { api } from "@/lib/api";
import type { Signal } from "@/lib/types";

const statusFilters = [
  { label: "All", value: "all" },
  { label: "Executed", value: "executed" },
  { label: "Rejected", value: "rejected" },
  { label: "Duplicate", value: "duplicate_signal" },
  { label: "Manual Review", value: "requires_manual_review" },
  { label: "Edits", value: "edits" }
] as const;

export default function SignalsPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [activeFilter, setActiveFilter] = useState<(typeof statusFilters)[number]["value"]>("all");
  const [search, setSearch] = useState("");
  const signals = useQuery({ queryKey: ["signals"], queryFn: api.signals });
  const detail = useQuery({
    queryKey: ["signal", selectedId],
    queryFn: () => api.signal(selectedId as number),
    enabled: selectedId !== null
  });
  const reprocess = useMutation({
    mutationFn: (id: number) => api.reprocessSignal(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["signals"] });
      queryClient.invalidateQueries({ queryKey: ["signal", selectedId] });
    }
  });

  const selected = detail.data;
  const allSignals = signals.data || [];
  const filteredSignals = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();
    return allSignals.filter((signal) => {
      const matchesFilter =
        activeFilter === "all" ||
        signal.status === activeFilter ||
        signal.rejection_reason === activeFilter ||
        (activeFilter === "edits" && signal.is_edit);
      if (!matchesFilter) return false;
      if (!normalizedSearch) return true;
      const haystack = [
        signal.raw_text,
        signal.telegram_chat_id,
        signal.symbol,
        signal.side,
        signal.status,
        signal.rejection_reason
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(normalizedSearch);
    });
  }, [activeFilter, allSignals, search]);

  const filterCount = (value: (typeof statusFilters)[number]["value"]) => {
    if (value === "all") return allSignals.length;
    if (value === "edits") return allSignals.filter((signal) => signal.is_edit).length;
    return allSignals.filter((signal) => signal.status === value || signal.rejection_reason === value).length;
  };

  return (
    <AppShell>
      <PageHeader title="Signals" description="Incoming Telegram messages, parser output, validation status, and logs." />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_420px]">
        <Card>
          <CardHeader className="gap-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
              <div>
                <CardTitle>Signal Queue</CardTitle>
                <p className="mt-1 text-sm text-muted-foreground">
                  Showing {filteredSignals.length} of {allSignals.length} signals
                </p>
              </div>
              <div className="relative w-full lg:max-w-xs">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  className="pl-9"
                  placeholder="Search source, text, reason"
                />
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {statusFilters.map((filter) => (
                <Button
                  key={filter.value}
                  type="button"
                  size="sm"
                  variant={activeFilter === filter.value ? "primary" : "outline"}
                  onClick={() => setActiveFilter(filter.value)}
                >
                  {filter.label}
                  <span className="rounded bg-black/10 px-1.5 py-0.5 text-[11px]">{filterCount(filter.value)}</span>
                </Button>
              ))}
            </div>
          </CardHeader>
          <CardContent>
            <Table>
              <thead>
                <tr>
                  <Th>Time</Th>
                  <Th>Source</Th>
                  <Th>Raw message</Th>
                  <Th>Symbol</Th>
                  <Th>Side</Th>
                  <Th>Confidence</Th>
                  <Th>Status</Th>
                  <Th>Reason</Th>
                </tr>
              </thead>
              <tbody>
                {filteredSignals.map((signal) => (
                  <tr
                    key={signal.id}
                    className={`cursor-pointer hover:bg-muted/60 ${selectedId === signal.id ? "bg-muted/70" : ""}`}
                    onClick={() => setSelectedId(signal.id)}
                  >
                    <Td>{new Date(signal.created_at).toLocaleString()}</Td>
                    <Td>{signal.telegram_chat_id}</Td>
                    <Td className="max-w-sm truncate">{signal.raw_text}</Td>
                    <Td>{signal.symbol || "-"}</Td>
                    <Td>{signal.side || "-"}</Td>
                    <Td>{signal.confidence === null ? "-" : signal.confidence.toFixed(2)}</Td>
                    <Td><StatusBadge status={signal.status} /></Td>
                    <Td className="max-w-xs truncate">{signal.rejection_reason || "-"}</Td>
                  </tr>
                ))}
                {filteredSignals.length === 0 ? (
                  <tr>
                    <Td colSpan={8} className="py-8 text-center text-muted-foreground">
                      No signals match the current filters.
                    </Td>
                  </tr>
                ) : null}
              </tbody>
            </Table>
          </CardContent>
        </Card>
        <SignalDetail signal={selected} loading={detail.isLoading} onReprocess={(id) => reprocess.mutate(id)} />
      </div>
    </AppShell>
  );
}

function SignalDetail({
  signal,
  loading,
  onReprocess
}: {
  signal?: Signal;
  loading: boolean;
  onReprocess: (id: number) => void;
}) {
  return (
    <Card className="xl:sticky xl:top-6 xl:self-start">
      <CardHeader>
        <CardTitle>Signal Detail</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {loading ? <p className="text-sm text-muted-foreground">Loading signal...</p> : null}
        {!loading && !signal ? <p className="text-sm text-muted-foreground">Select a signal to inspect parser output and logs.</p> : null}
        {signal ? (
          <>
            <div className="flex items-center justify-between gap-3">
              <StatusBadge status={signal.status} />
              <Button size="sm" variant="outline" onClick={() => onReprocess(signal.id)}>
                <RefreshCw size={14} />
                Reprocess
              </Button>
            </div>
            <section>
              <div className="mb-2 text-sm font-medium">Raw Text</div>
              <pre className="max-h-48 overflow-auto rounded-md bg-muted p-3 text-xs">{signal.raw_text}</pre>
            </section>
            <section>
              <div className="mb-2 text-sm font-medium">Parsed JSON</div>
              <pre className="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">
                {JSON.stringify(signal.parsed_json, null, 2)}
              </pre>
            </section>
            <section>
              <div className="mb-2 text-sm font-medium">Logs</div>
              <div className="space-y-2">
                {(signal.logs || []).map((log) => (
                  <div key={log.id} className="rounded-md border border-border p-3">
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="font-medium">{log.step}</span>
                      <StatusBadge status={log.status} />
                    </div>
                    <p className="mt-2 text-sm text-muted-foreground">{log.message}</p>
                  </div>
                ))}
              </div>
            </section>
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}
