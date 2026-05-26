export type User = {
  id: number;
  email: string;
  is_active: boolean;
  created_at: string;
};

export type RiskSettings = {
  id: number;
  copying_enabled: boolean;
  execution_mode: "MOCK" | "REAL_DISABLED";
  risk_mode: "FIXED_LOT" | "RISK_PERCENT";
  fixed_lot: string;
  risk_percent: string | null;
  max_daily_trades: number;
  max_open_trades: number;
  max_daily_loss: string | null;
  require_stop_loss: boolean;
  require_take_profit: boolean;
  min_confidence: string;
  allowed_symbols: string[];
  symbol_mappings: Record<string, string>;
  slippage_points: number;
  allow_market_execution: boolean;
  allow_pending_orders: boolean;
};

export type TelegramSource = {
  id: number;
  source_secret: string;
  webhook_url: string;
  chat_id: string | null;
  chat_title: string | null;
  allowed_chat_ids: string[];
  allow_unknown_chats: boolean;
  status: string;
  created_at: string;
  updated_at: string;
};

export type TradingAccount = {
  id: number;
  provider: string;
  name: string;
  account_ref: string;
  status: string;
  balance: string;
  currency: string;
  created_at: string;
  updated_at: string;
};

export type ExecutionLog = {
  id: number;
  step: string;
  status: string;
  message: string;
  meta: Record<string, unknown>;
  created_at: string;
};

export type Signal = {
  id: number;
  telegram_source_id: number;
  telegram_message_id: string;
  telegram_chat_id: string;
  raw_text: string;
  raw_update?: Record<string, unknown>;
  parsed_json: Record<string, unknown> | null;
  confidence: number | null;
  intent: string | null;
  symbol: string | null;
  side: string | null;
  status: string;
  rejection_reason: string | null;
  is_edit: boolean;
  total_internal_latency_ms: number | null;
  parser_latency_ms: number | null;
  validation_latency_ms: number | null;
  execution_adapter_latency_ms: number | null;
  logs?: ExecutionLog[];
  created_at: string;
  updated_at: string;
};

export type Trade = {
  id: number;
  signal_id: number | null;
  trading_account_id: number;
  symbol: string;
  side: string | null;
  entry_type: string | null;
  entry_price: number | null;
  stop_loss: number | null;
  take_profit: number[];
  lot_size: string;
  status: string;
  execution_mode: string;
  broker_order_id: string | null;
  error_message: string | null;
  opened_at: string | null;
  closed_at: string | null;
  logs?: ExecutionLog[];
  created_at: string;
  updated_at: string;
};

export type DashboardSummary = {
  total_signals: number;
  valid_signals: number;
  rejected_signals: number;
  copied_trades: number;
  failed_executions: number;
  duplicate_signals: number;
  p50_internal_latency_ms: number | null;
  p95_internal_latency_ms: number | null;
  p99_internal_latency_ms: number | null;
  slowest_signal_today: Signal | null;
  copying_enabled: boolean;
  execution_mode: string;
  latest_signals: Signal[];
  latest_trades: Trade[];
};
