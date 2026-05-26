"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clipboard, RefreshCw, Send, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Textarea } from "@/components/ui/input";
import { api } from "@/lib/api";

const sampleSignal = `BUY XAUUSD
Entry: 2350
SL: 2340
TP1: 2360
TP2: 2370`;

export default function TelegramSettingsPage() {
  const queryClient = useQueryClient();
  const [testText, setTestText] = useState(sampleSignal);
  const [allowedChatIds, setAllowedChatIds] = useState("");
  const [allowUnknownChats, setAllowUnknownChats] = useState(true);
  const source = useQuery({ queryKey: ["telegram-source"], queryFn: api.telegramSource });
  const regenerate = useMutation({
    mutationFn: api.regenerateTelegramSecret,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["telegram-source"] })
  });
  const saveSecurity = useMutation({
    mutationFn: () =>
      api.updateTelegramSource({
        allowed_chat_ids: allowedChatIds
          .split(/[\n,]/)
          .map((chatId) => chatId.trim())
          .filter(Boolean),
        allow_unknown_chats: allowUnknownChats
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["telegram-source"] })
  });
  const sendTest = useMutation({ mutationFn: () => api.sendTestMessage(testText) });
  const sourceSecret = source.data?.source_secret || "";
  const endpointPath = sourceSecret ? `/api/telegram/webhook/${sourceSecret}` : "";
  const secretPreview = sourceSecret ? `...${sourceSecret.slice(-8)}` : "-";
  const setWebhookTemplate = endpointPath
    ? `https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=<PUBLIC_BACKEND_URL>${endpointPath}`
    : "";

  useEffect(() => {
    if (!source.data) return;
    setAllowedChatIds((source.data.allowed_chat_ids || []).join("\n"));
    setAllowUnknownChats(source.data.allow_unknown_chats);
  }, [source.data]);

  return (
    <AppShell>
      <PageHeader title="Telegram Source" description="Webhook setup for channel and group signal ingestion." />
      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Webhook URL</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>URL</Label>
              <div className="flex gap-2">
                <Input readOnly value={source.data?.webhook_url || ""} />
                <Button type="button" variant="outline" onClick={() => navigator.clipboard.writeText(source.data?.webhook_url || "")}>
                  <Clipboard size={16} />
                </Button>
              </div>
            </div>
            <div className="grid gap-3 text-sm sm:grid-cols-2">
              <div><span className="text-muted-foreground">Source ID</span><div>{source.data?.id || "-"}</div></div>
              <div><span className="text-muted-foreground">Secret</span><div>{secretPreview}</div></div>
              <div><span className="text-muted-foreground">Chat</span><div>{source.data?.chat_title || "Not seen yet"}</div></div>
              <div><span className="text-muted-foreground">Status</span><div>{source.data?.status || "-"}</div></div>
            </div>
            <Button variant="outline" onClick={() => regenerate.mutate()} disabled={regenerate.isPending}>
              <RefreshCw size={16} />
              Regenerate secret
            </Button>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Active Telegram Endpoint</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              Telegram must point to this source secret. Localhost URLs work only for in-app test messages; real Telegram delivery needs a public HTTPS backend URL.
            </div>
            <div className="space-y-2">
              <Label>Endpoint path</Label>
              <div className="flex gap-2">
                <Input readOnly value={endpointPath} />
                <Button type="button" variant="outline" onClick={() => navigator.clipboard.writeText(endpointPath)}>
                  <Clipboard size={16} />
                </Button>
              </div>
            </div>
            <div className="space-y-2">
              <Label>setWebhook template</Label>
              <div className="flex gap-2">
                <Input readOnly value={setWebhookTemplate} />
                <Button type="button" variant="outline" onClick={() => navigator.clipboard.writeText(setWebhookTemplate)}>
                  <Clipboard size={16} />
                </Button>
              </div>
            </div>
            <div className="flex items-start gap-2 text-sm text-muted-foreground">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <span>Keep bot tokens out of screenshots, commits, and shared chats. SignalFlow remains in mock execution unless real execution is explicitly enabled.</span>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Trusted Chats</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-md border border-border bg-muted p-3 text-sm text-muted-foreground">
              Lock this source to known Telegram chat IDs before staging with real groups or channels. Unknown chats are convenient during setup, but should be disabled for production.
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={allowUnknownChats}
                onChange={(event) => setAllowUnknownChats(event.target.checked)}
                className="h-4 w-4 rounded border-border"
              />
              Allow unknown chats while testing
            </label>
            <div className="space-y-2">
              <Label>Allowed chat IDs</Label>
              <Textarea
                value={allowedChatIds}
                onChange={(event) => setAllowedChatIds(event.target.value)}
                placeholder="-1001234567890"
              />
              <p className="text-xs text-muted-foreground">
                Enter one chat ID per line. Current last-seen chat: {source.data?.chat_id || "not seen yet"}.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {source.data?.chat_id ? (
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    const existing = new Set(
                      allowedChatIds
                        .split(/[\n,]/)
                        .map((chatId) => chatId.trim())
                        .filter(Boolean)
                    );
                    existing.add(source.data?.chat_id || "");
                    setAllowedChatIds(Array.from(existing).join("\n"));
                  }}
                >
                  Add last-seen chat
                </Button>
              ) : null}
              <Button onClick={() => saveSecurity.mutate()} disabled={saveSecurity.isPending}>
                Save trusted chats
              </Button>
            </div>
            {saveSecurity.data ? <p className="text-sm text-muted-foreground">Trusted chat controls saved.</p> : null}
            {saveSecurity.error ? <p className="text-sm text-red-600">{saveSecurity.error.message}</p> : null}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Setup Guide</CardTitle></CardHeader>
          <CardContent>
            <ol className="list-decimal space-y-2 pl-5 text-sm text-muted-foreground">
              <li>Create a Telegram bot with BotFather.</li>
              <li>Add the bot to your signal channel or group.</li>
              <li>Make the bot an admin if the source requires admin visibility.</li>
              <li>Set the Telegram webhook to the generated URL.</li>
              <li>Send a test signal and inspect the Signals page.</li>
            </ol>
          </CardContent>
        </Card>
        <Card className="xl:col-span-2">
          <CardHeader><CardTitle>Test Signal Sender</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <Textarea value={testText} onChange={(event) => setTestText(event.target.value)} />
            <Button onClick={() => sendTest.mutate()} disabled={sendTest.isPending}>
              <Send size={16} />
              Send test signal
            </Button>
            {sendTest.data ? <p className="text-sm text-muted-foreground">Signal {sendTest.data.signal_id} stored with status {sendTest.data.status}.</p> : null}
            {sendTest.error ? <p className="text-sm text-red-600">{sendTest.error.message}</p> : null}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
