"use client";

import { getToken } from "@/lib/auth";
import type {
  DashboardSummary,
  RiskSettings,
  Signal,
  TelegramSource,
  Trade,
  TradingAccount,
  User
} from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || "Request failed");
  }
  return response.json();
}

export const api = {
  login: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    }),
  register: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password })
    }),
  me: () => request<User>("/api/auth/me"),
  dashboard: () => request<DashboardSummary>("/api/dashboard/summary"),
  risk: () => request<RiskSettings>("/api/settings/risk"),
  updateRisk: (payload: Partial<RiskSettings>) =>
    request<RiskSettings>("/api/settings/risk", {
      method: "PUT",
      body: JSON.stringify(payload)
    }),
  pause: () => request<RiskSettings>("/api/settings/copying/pause", { method: "POST" }),
  resume: () => request<RiskSettings>("/api/settings/copying/resume", { method: "POST" }),
  telegramSource: () => request<TelegramSource>("/api/telegram/source"),
  updateTelegramSource: (payload: Pick<TelegramSource, "allowed_chat_ids" | "allow_unknown_chats">) =>
    request<TelegramSource>("/api/telegram/source", {
      method: "PUT",
      body: JSON.stringify(payload)
    }),
  regenerateTelegramSecret: () =>
    request<TelegramSource>("/api/telegram/source/regenerate-secret", { method: "POST" }),
  sendTestMessage: (text: string) =>
    request<{ signal_id: number; status: string }>("/api/telegram/test-message", {
      method: "POST",
      body: JSON.stringify({ text })
    }),
  signals: () => request<Signal[]>("/api/signals"),
  signal: (id: number) => request<Signal>(`/api/signals/${id}`),
  reprocessSignal: (id: number) => request<Signal>(`/api/signals/${id}/reprocess`, { method: "POST" }),
  trades: () => request<Trade[]>("/api/trades"),
  trade: (id: number) => request<Trade>(`/api/trades/${id}`),
  mockCloseTrade: (id: number) => request<Trade>(`/api/trades/${id}/mock-close`, { method: "POST" }),
  mockModifyTrade: (id: number, payload: { stop_loss?: number; take_profit?: number[] }) =>
    request<Trade>(`/api/trades/${id}/mock-modify`, {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  tradingAccount: () => request<TradingAccount | null>("/api/trading-account"),
  createMockAccount: (payload: Partial<TradingAccount>) =>
    request<TradingAccount>("/api/trading-account/mock", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  updateMockAccount: (payload: Partial<TradingAccount>) =>
    request<TradingAccount>("/api/trading-account/mock", {
      method: "PUT",
      body: JSON.stringify(payload)
    })
};
