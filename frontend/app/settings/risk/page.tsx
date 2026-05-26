"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pause, Play, Save } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { api } from "@/lib/api";
import type { RiskSettings } from "@/lib/types";

type RiskForm = {
  execution_mode: "MOCK" | "REAL_DISABLED";
  risk_mode: "FIXED_LOT" | "RISK_PERCENT";
  fixed_lot: string;
  risk_percent: string;
  max_daily_trades: string;
  max_open_trades: string;
  max_daily_loss: string;
  require_stop_loss: boolean;
  require_take_profit: boolean;
  min_confidence: string;
  allowed_symbols: string;
  symbol_mappings: string;
  slippage_points: string;
  allow_market_execution: boolean;
  allow_pending_orders: boolean;
};

function toForm(settings: RiskSettings): RiskForm {
  return {
    execution_mode: settings.execution_mode,
    risk_mode: settings.risk_mode,
    fixed_lot: String(settings.fixed_lot),
    risk_percent: String(settings.risk_percent || ""),
    max_daily_trades: String(settings.max_daily_trades),
    max_open_trades: String(settings.max_open_trades),
    max_daily_loss: String(settings.max_daily_loss || ""),
    require_stop_loss: settings.require_stop_loss,
    require_take_profit: settings.require_take_profit,
    min_confidence: String(settings.min_confidence),
    allowed_symbols: settings.allowed_symbols.join(", "),
    symbol_mappings: JSON.stringify(settings.symbol_mappings, null, 2),
    slippage_points: String(settings.slippage_points),
    allow_market_execution: settings.allow_market_execution,
    allow_pending_orders: settings.allow_pending_orders
  };
}

export default function RiskSettingsPage() {
  const queryClient = useQueryClient();
  const { data } = useQuery({ queryKey: ["risk"], queryFn: api.risk });
  const [form, setForm] = useState<RiskForm | null>(null);

  useEffect(() => {
    if (data) setForm(toForm(data));
  }, [data]);

  const update = useMutation({
    mutationFn: (payload: Partial<RiskSettings>) => api.updateRisk(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["risk"] })
  });
  const pause = useMutation({ mutationFn: api.pause, onSuccess: () => queryClient.invalidateQueries({ queryKey: ["risk"] }) });
  const resume = useMutation({ mutationFn: api.resume, onSuccess: () => queryClient.invalidateQueries({ queryKey: ["risk"] }) });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!form) return;
    update.mutate({
      execution_mode: form.execution_mode,
      risk_mode: form.risk_mode,
      fixed_lot: form.fixed_lot,
      risk_percent: form.risk_percent || null,
      max_daily_trades: Number(form.max_daily_trades),
      max_open_trades: Number(form.max_open_trades),
      max_daily_loss: form.max_daily_loss || null,
      require_stop_loss: form.require_stop_loss,
      require_take_profit: form.require_take_profit,
      min_confidence: form.min_confidence,
      allowed_symbols: form.allowed_symbols.split(",").map((value) => value.trim().toUpperCase()).filter(Boolean),
      symbol_mappings: JSON.parse(form.symbol_mappings || "{}"),
      slippage_points: Number(form.slippage_points),
      allow_market_execution: form.allow_market_execution,
      allow_pending_orders: form.allow_pending_orders
    } as Partial<RiskSettings>);
  }

  return (
    <AppShell>
      <PageHeader
        title="Risk Settings"
        description="Controls that gate every parsed signal before mock execution."
        action={data ? <StatusBadge status={data.copying_enabled ? "active" : "paused"} /> : null}
      />
      <Card className="mb-6 border-amber-200 bg-amber-50">
        <CardContent className="space-y-2 p-4 text-sm text-amber-900">
          <p>SignalFlow starts in mock mode. Real broker execution remains disabled unless the backend feature flag is explicitly changed.</p>
          <p>Trading automation can lose money. SignalFlow does not guarantee profit, fills, latency, or slippage outcomes. Users are responsible for their risk settings and should test real broker integrations in demo accounts only.</p>
        </CardContent>
      </Card>
      {form ? (
        <form onSubmit={submit} className="space-y-6">
          <Card>
            <CardHeader><CardTitle>Execution Controls</CardTitle></CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              <Field label="Execution mode">
                <select className="h-10 w-full rounded-md border border-border bg-white px-3 text-sm" value={form.execution_mode} onChange={(event) => setForm({ ...form, execution_mode: event.target.value as RiskForm["execution_mode"] })}>
                  <option value="MOCK">MOCK</option>
                  <option value="REAL_DISABLED">REAL_DISABLED</option>
                </select>
              </Field>
              <Field label="Risk mode">
                <select className="h-10 w-full rounded-md border border-border bg-white px-3 text-sm" value={form.risk_mode} onChange={(event) => setForm({ ...form, risk_mode: event.target.value as RiskForm["risk_mode"] })}>
                  <option value="FIXED_LOT">FIXED_LOT</option>
                  <option value="RISK_PERCENT">RISK_PERCENT</option>
                </select>
              </Field>
              <Field label="Minimum confidence">
                <Input value={form.min_confidence} onChange={(event) => setForm({ ...form, min_confidence: event.target.value })} />
              </Field>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Limits</CardTitle></CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              <Field label="Fixed lot"><Input value={form.fixed_lot} onChange={(event) => setForm({ ...form, fixed_lot: event.target.value })} /></Field>
              <Field label="Risk percent"><Input value={form.risk_percent} onChange={(event) => setForm({ ...form, risk_percent: event.target.value })} /></Field>
              <Field label="Max daily trades"><Input value={form.max_daily_trades} onChange={(event) => setForm({ ...form, max_daily_trades: event.target.value })} /></Field>
              <Field label="Max open trades"><Input value={form.max_open_trades} onChange={(event) => setForm({ ...form, max_open_trades: event.target.value })} /></Field>
              <Field label="Max daily loss"><Input value={form.max_daily_loss} onChange={(event) => setForm({ ...form, max_daily_loss: event.target.value })} /></Field>
              <Field label="Slippage points"><Input value={form.slippage_points} onChange={(event) => setForm({ ...form, slippage_points: event.target.value })} /></Field>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Signal Requirements</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <Checkbox label="Require stop loss" checked={form.require_stop_loss} onChange={(checked) => setForm({ ...form, require_stop_loss: checked })} />
              <Checkbox label="Require take profit" checked={form.require_take_profit} onChange={(checked) => setForm({ ...form, require_take_profit: checked })} />
              <Checkbox label="Allow market execution" checked={form.allow_market_execution} onChange={(checked) => setForm({ ...form, allow_market_execution: checked })} />
              <Checkbox label="Allow pending orders" checked={form.allow_pending_orders} onChange={(checked) => setForm({ ...form, allow_pending_orders: checked })} />
              <Field label="Allowed symbols">
                <Input value={form.allowed_symbols} onChange={(event) => setForm({ ...form, allowed_symbols: event.target.value })} />
              </Field>
              <Field label="Symbol mappings JSON">
                <textarea className="min-h-28 w-full rounded-md border border-border px-3 py-2 text-sm" value={form.symbol_mappings} onChange={(event) => setForm({ ...form, symbol_mappings: event.target.value })} />
              </Field>
            </CardContent>
          </Card>
          <div className="flex flex-wrap gap-3">
            <Button type="submit" disabled={update.isPending}><Save size={16} />Save settings</Button>
            {data?.copying_enabled ? (
              <Button type="button" variant="outline" onClick={() => pause.mutate()}><Pause size={16} />Pause copying</Button>
            ) : (
              <Button type="button" variant="outline" onClick={() => resume.mutate()}><Play size={16} />Resume copying</Button>
            )}
          </div>
          {update.error ? <p className="text-sm text-red-600">{update.error.message}</p> : null}
        </form>
      ) : (
        <p className="text-sm text-muted-foreground">Loading settings...</p>
      )}
    </AppShell>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="space-y-2"><Label>{label}</Label>{children}</div>;
}

function Checkbox({ label, checked, onChange }: { label: string; checked: boolean; onChange: (checked: boolean) => void }) {
  return (
    <label className="flex items-center gap-3 text-sm">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} className="h-4 w-4 accent-cyan-700" />
      {label}
    </label>
  );
}
