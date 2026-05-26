# SignalFlow

SignalFlow is a cloud Telegram signal copier MVP. It receives Telegram channel or group messages, parses trading signals into structured JSON, validates them against user risk settings, and sends accepted instructions to a mock execution adapter.

## Safety

SignalFlow defaults to `MOCK` execution. It does not place real trades by default. The MetaApi adapter is only a guarded skeleton and refuses real execution unless `ENABLE_REAL_EXECUTION=true` is deliberately configured.

## Run Locally

```bash
docker compose up --build
```

Backend API docs:

```text
http://localhost:8000/docs
```

Frontend:

```text
http://localhost:3001
```

Low-latency execution engine:

```text
http://localhost:8080/health
```

## First Test Flow

1. Open `http://localhost:3001`.
2. Register a user.
3. Go to Settings -> Trading Account and create a mock account.
4. Go to Settings -> Risk and resume copying.
5. Go to Settings -> Telegram and send a test signal.
6. Open Signals to inspect raw text, parsed JSON, rejection reasons, and logs.
7. Open Trades to see the mock trade and broker order ID.
8. Open Dashboard to review metrics.

New accounts start paused with mock execution enabled.

## Telegram Bot Setup

1. Create a Telegram bot with BotFather.
2. Add the bot to the signal channel or group.
3. Make the bot admin if the source requires admin visibility.
4. Copy the SignalFlow webhook URL from Settings -> Telegram.
5. Set the Telegram webhook to that URL.
6. Send a test signal in the channel or group.

Example webhook setup:

```bash
curl "https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook?url=<SIGNALFLOW_WEBHOOK_URL>"
```

For local Telegram testing, expose the backend with ngrok or another public tunnel:

```bash
ngrok http 8000
```

Then set `BACKEND_PUBLIC_URL` to the public tunnel URL and restart the backend, or paste the tunnel URL plus `/api/telegram/webhook/<source_secret>` into Telegram's `setWebhook` call.

On Windows, you can set and verify the webhook with the helper script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\set-telegram-webhook.ps1 `
  -BotToken "<TELEGRAM_BOT_TOKEN>" `
  -PublicBackendUrl "https://your-public-backend.example.com" `
  -SourceSecret "<SOURCE_SECRET>" `
  -DropPendingUpdates
```

`SOURCE_SECRET` is shown on Settings -> Telegram. The script prints webhook status but should not be committed with a real bot token.

### Stable Tunnel For Repeat Testing

Quick tunnels are useful for one-off validation, but their hostnames change. For repeat Telegram testing, use one of these:

- ngrok with a reserved/static domain.
- Cloudflare Tunnel with a named tunnel and DNS route.
- A deployed backend behind a normal HTTPS domain.

After choosing a stable HTTPS URL, set Telegram's webhook to:

```text
https://<stable-backend-domain>/api/telegram/webhook/<source_secret>
```

For production-like latency tests, keep the backend and execution engine as warm long-running services. Do not use cold-start serverless functions for the hot path.

### Token Rotation

If a bot token was pasted into chat, logs, or a shared document, rotate it with BotFather:

1. Open `@BotFather`.
2. Send `/revoke`.
3. Choose the bot.
4. Copy the new token into your local secret store or `.env`.
5. Run the webhook helper again with the new token.

## Manual Webhook Test

```bash
curl -X POST "http://localhost:8000/api/telegram/webhook/<source_secret>" \
  -H "Content-Type: application/json" \
  -d '{
    "update_id": 1001,
    "channel_post": {
      "message_id": 55,
      "date": 1700000000,
      "chat": {"id": "-100123", "title": "Signals", "type": "channel"},
      "text": "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP1: 2360\nTP2: 2370"
    }
  }'
```

## Sample Signals

```text
BUY XAUUSD
Entry: 2350
SL: 2340
TP1: 2360
TP2: 2370
```

```text
SELL GOLD NOW
SL 2380
TP 2350
```

```text
XAUUSD BUY 2350
SL 2340
TP 2360
```

## Pause And Resume Copying

Use Settings -> Risk to pause or resume copying. The API endpoints are:

- `POST /api/settings/copying/pause`
- `POST /api/settings/copying/resume`

Paused copying rejects parsed signals before execution.

## Future MetaApi Integration

The backend includes `MetaApiExecutionAdapter` as a future adapter boundary. Broker work should plug into the existing `ExecutionAdapter` interface:

- connect account
- fetch account info
- place market order
- place pending order
- modify SL/TP
- close order

Risk validation already blocks real execution when `ENABLE_REAL_EXECUTION=false`.

## Staging And Production Hardening

See `docs/staging-deployment.md` for the staged rollout checklist covering stable HTTPS hosting, secrets, managed Postgres backups, observability, source allowlisting, Redis idempotency, CI/CD, demo-only broker testing, security review, and risk disclaimers.

## Low-Latency Execution Design

SignalFlow includes a separate Go execution engine under `services/execution-engine`.

SignalFlow frames the latency target as a 2.5ms target for internal hot-path decision latency after the backend receives a Telegram update. This includes deterministic parsing, cached risk validation, duplicate detection, order request creation, and handoff to the execution adapter.

The target does not include Telegram network delivery time, internet routing, broker API latency, broker execution latency, slippage, or order fill time. Latency depends on Telegram, network, broker, and execution venue.

### Hot Path

`POST /hot-path/signal`

The hot path is designed to:

- avoid database reads during execution
- avoid database writes before order handoff
- avoid Celery/RQ before execution
- avoid AI/LLM calls before execution
- use precompiled deterministic parser rules
- use in-memory user risk settings cache
- use Redis or in-memory idempotency for duplicate detection
- hand off to the mock execution adapter by default
- emit timing metrics for parser, validation, adapter, and total internal latency

If risk settings are missing from cache, the execution engine rejects safely instead of delaying execution with a PostgreSQL read.

The FastAPI Telegram webhook can hand off to this service before cold-path persistence by setting:

```env
ENABLE_HOT_PATH_EXECUTION=true
EXECUTION_ENGINE_URL=http://execution-engine:8080
```

This is disabled by default. With the flag off, the MVP continues to use the existing safe FastAPI mock execution flow.

### Cold Path

Cold-path tasks must not block trade handoff:

- write full logs to PostgreSQL
- update dashboard metrics
- store raw Telegram payloads
- send notifications
- run analytics
- handle AI/manual review for unclear signals

Signals that do not match known high-confidence patterns are marked for manual review and can be sent to a cold-path AI parser later. AI parsing is never used before execution.

### Production Notes

- Run the execution engine as a warm long-running service.
- Do not use cold-start serverless functions for the hot path.
- Deploy close to the broker/trading server region, not necessarily closest to the user.
- Use Redis for fast idempotency and cache invalidation events.
- Keep PostgreSQL out of the execution path.
- Use structured logs asynchronously.
- Prefer persistent WebSocket/TCP broker connections where available.
- Avoid opening a new broker connection per trade.
- Avoid browser automation for execution.
- Keep real execution behind `ENABLE_REAL_EXECUTION=true` and test carefully.

When hot-path mode is enabled, the FastAPI backend publishes a Redis invalidation event and pushes a fresh risk settings snapshot to the execution engine cache after risk settings or mock account updates.

### Benchmarking

From `services/execution-engine`:

```bash
go test ./... -bench=. -benchmem
```

Benchmark targets:

- parser under 1ms for common signals
- parser + validation under 2.5ms p50
- full hot path with mock adapter under 5ms p50 locally

For HTTP load testing, use k6 or vegeta against `/hot-path/signal` and report p50, p95, and p99 latency.
