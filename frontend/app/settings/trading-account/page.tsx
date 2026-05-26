"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { api } from "@/lib/api";

export default function TradingAccountPage() {
  const queryClient = useQueryClient();
  const account = useQuery({ queryKey: ["trading-account"], queryFn: api.tradingAccount });
  const [form, setForm] = useState({ name: "Mock Account", account_ref: "mock-primary", balance: "10000", currency: "USD", status: "active" });
  useEffect(() => {
    if (account.data) {
      setForm({
        name: account.data.name,
        account_ref: account.data.account_ref,
        balance: String(account.data.balance),
        currency: account.data.currency,
        status: account.data.status
      });
    }
  }, [account.data]);

  const save = useMutation({
    mutationFn: () => account.data ? api.updateMockAccount(form) : api.createMockAccount(form),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["trading-account"] })
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <AppShell>
      <PageHeader title="Trading Account" description="Mock account setup for safe end-to-end execution testing." />
      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Mock Account</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={submit} className="space-y-4">
              <Field label="Name"><Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></Field>
              <Field label="Account reference"><Input value={form.account_ref} onChange={(event) => setForm({ ...form, account_ref: event.target.value })} /></Field>
              <Field label="Balance"><Input value={form.balance} onChange={(event) => setForm({ ...form, balance: event.target.value })} /></Field>
              <Field label="Currency"><Input value={form.currency} onChange={(event) => setForm({ ...form, currency: event.target.value.toUpperCase() })} /></Field>
              <Field label="Status">
                <select className="h-10 w-full rounded-md border border-border bg-white px-3 text-sm" value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value })}>
                  <option value="active">active</option>
                  <option value="paused">paused</option>
                </select>
              </Field>
              <Button type="submit" disabled={save.isPending}><Save size={16} />Save mock account</Button>
              {save.error ? <p className="text-sm text-red-600">{save.error.message}</p> : null}
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Execution Mode</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between rounded-md border border-border p-4">
              <div>
                <div className="font-medium">Provider</div>
                <div className="text-sm text-muted-foreground">{account.data?.provider || "MOCK"}</div>
              </div>
              <StatusBadge status={account.data?.status || "not configured"} />
            </div>
            <div className="rounded-md border border-border p-4 text-sm text-muted-foreground">
              MetaApi integration is represented as a backend adapter skeleton. Real execution is blocked unless `ENABLE_REAL_EXECUTION=true` and broker credentials are deliberately configured.
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="space-y-2"><Label>{label}</Label>{children}</div>;
}

