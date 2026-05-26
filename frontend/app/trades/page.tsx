"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PencilLine, XCircle } from "lucide-react";
import { useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Table, Td, Th } from "@/components/ui/table";
import { api } from "@/lib/api";
import type { Trade } from "@/lib/types";

export default function TradesPage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newStopLoss, setNewStopLoss] = useState("");
  const trades = useQuery({ queryKey: ["trades"], queryFn: api.trades });
  const detail = useQuery({
    queryKey: ["trade", selectedId],
    queryFn: () => api.trade(selectedId as number),
    enabled: selectedId !== null
  });
  const closeMutation = useMutation({
    mutationFn: (id: number) => api.mockCloseTrade(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trades"] });
      queryClient.invalidateQueries({ queryKey: ["trade", selectedId] });
    }
  });
  const modifyMutation = useMutation({
    mutationFn: ({ id, stop_loss }: { id: number; stop_loss: number }) => api.mockModifyTrade(id, { stop_loss }),
    onSuccess: () => {
      setNewStopLoss("");
      queryClient.invalidateQueries({ queryKey: ["trades"] });
      queryClient.invalidateQueries({ queryKey: ["trade", selectedId] });
    }
  });

  return (
    <AppShell>
      <PageHeader title="Trades" description="Mock execution records, broker IDs, and order lifecycle logs." />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_420px]">
        <Card>
          <CardHeader>
            <CardTitle>Trade Ledger</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <thead>
                <tr>
                  <Th>Time</Th>
                  <Th>Symbol</Th>
                  <Th>Side</Th>
                  <Th>Lot</Th>
                  <Th>Entry</Th>
                  <Th>SL</Th>
                  <Th>TP</Th>
                  <Th>Status</Th>
                  <Th>Broker order</Th>
                </tr>
              </thead>
              <tbody>
                {(trades.data || []).map((trade) => (
                  <tr key={trade.id} className="cursor-pointer hover:bg-muted/60" onClick={() => setSelectedId(trade.id)}>
                    <Td>{new Date(trade.created_at).toLocaleString()}</Td>
                    <Td>{trade.symbol}</Td>
                    <Td>{trade.side || "-"}</Td>
                    <Td>{trade.lot_size}</Td>
                    <Td>{trade.entry_price ?? "market"}</Td>
                    <Td>{trade.stop_loss ?? "-"}</Td>
                    <Td>{trade.take_profit.join(", ") || "-"}</Td>
                    <Td><StatusBadge status={trade.status} /></Td>
                    <Td>{trade.broker_order_id || "-"}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </CardContent>
        </Card>
        <TradeDetail
          trade={detail.data}
          loading={detail.isLoading}
          newStopLoss={newStopLoss}
          setNewStopLoss={setNewStopLoss}
          onClose={(id) => closeMutation.mutate(id)}
          onModify={(id) => modifyMutation.mutate({ id, stop_loss: Number(newStopLoss) })}
        />
      </div>
    </AppShell>
  );
}

function TradeDetail({
  trade,
  loading,
  newStopLoss,
  setNewStopLoss,
  onClose,
  onModify
}: {
  trade?: Trade;
  loading: boolean;
  newStopLoss: string;
  setNewStopLoss: (value: string) => void;
  onClose: (id: number) => void;
  onModify: (id: number) => void;
}) {
  return (
    <Card className="xl:sticky xl:top-6 xl:self-start">
      <CardHeader>
        <CardTitle>Trade Detail</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {loading ? <p className="text-sm text-muted-foreground">Loading trade...</p> : null}
        {!loading && !trade ? <p className="text-sm text-muted-foreground">Select a trade to inspect execution logs.</p> : null}
        {trade ? (
          <>
            <div className="flex items-center justify-between">
              <div>
                <div className="font-medium">{trade.symbol} {trade.side}</div>
                <div className="text-sm text-muted-foreground">{trade.broker_order_id || "No broker order ID"}</div>
              </div>
              <StatusBadge status={trade.status} />
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><span className="text-muted-foreground">Lot</span><div>{trade.lot_size}</div></div>
              <div><span className="text-muted-foreground">Mode</span><div>{trade.execution_mode}</div></div>
              <div><span className="text-muted-foreground">Entry</span><div>{trade.entry_price ?? "market"}</div></div>
              <div><span className="text-muted-foreground">Stop loss</span><div>{trade.stop_loss ?? "-"}</div></div>
            </div>
            <div className="flex gap-2">
              <Button variant="danger" size="sm" onClick={() => onClose(trade.id)}>
                <XCircle size={14} />
                Mock close
              </Button>
            </div>
            <div className="space-y-2">
              <Label>Mock modify stop loss</Label>
              <div className="flex gap-2">
                <Input value={newStopLoss} onChange={(event) => setNewStopLoss(event.target.value)} placeholder="2350" />
                <Button variant="outline" onClick={() => onModify(trade.id)} disabled={!newStopLoss}>
                  <PencilLine size={14} />
                </Button>
              </div>
            </div>
            <section>
              <div className="mb-2 text-sm font-medium">Logs</div>
              <div className="space-y-2">
                {(trade.logs || []).map((log) => (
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

