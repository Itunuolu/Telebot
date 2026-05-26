# SignalFlow Staging Deployment Checklist

Use this checklist for mock-mode staging. Do not enable live broker execution in staging until demo-account testing is complete and reviewed.

## 1. Stable Hosted Backend URL And HTTPS

Recommended staging shape:

```text
Netlify frontend -> https://api.example.com FastAPI backend -> Postgres, Redis, worker, execution engine
```

Use a small VM or container host for the backend stack. Good first choices are DigitalOcean Droplet, Hetzner Cloud, AWS Lightsail, Fly.io Machines, or Railway. Put Caddy or Traefik in front of the backend for automatic HTTPS.

Do not use cold-start serverless functions for Telegram webhook execution or the low-latency execution engine.

## 2. Secrets Management

Store these as platform secrets, not in git:

- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET`
- `TELEGRAM_BOT_TOKEN`
- `METAAPI_TOKEN`
- `BACKEND_PUBLIC_URL`
- `FRONTEND_PUBLIC_URL`

Rotate the Telegram bot token any time it appears in chat, logs, screenshots, or commit history. Use `scripts/set-telegram-webhook.ps1` to set the new webhook without storing the token.

## 3. Managed Postgres Backups

Prefer managed Postgres for staging. Enable:

- daily automated backups
- point-in-time recovery if available
- backup retention of at least 7 days
- restore drill before live beta

If using a Postgres container, schedule `pg_dump` to off-machine object storage and test restore regularly.

Example backup command:

```bash
pg_dump "$DATABASE_URL" --format=custom --file "signalflow-$(date +%F).dump"
```

## 4. Observability And Alerting

SignalFlow exposes:

- `GET /health`
- `GET /metrics`

Scrape `/metrics` with Prometheus, Grafana Cloud, Better Stack, or another monitor. Alert on:

- backend health check failure
- worker container down
- Redis unavailable
- Postgres unavailable
- failed executions above baseline
- rejected signal spike
- p95 internal latency spike
- Telegram webhook last error from `getWebhookInfo`

## 5. Source Allowlisting

Before staging with real Telegram groups/channels:

1. Send one test message from the intended source.
2. Copy its `chat_id` from Settings -> Telegram.
3. Add it to Trusted Chats.
4. Disable "Allow unknown chats while testing".
5. Send a message from a different source and confirm it rejects as `telegram_chat_not_allowed`.

## 6. Redis Idempotency

Production duplicate protection uses Redis `SET NX` with `SIGNAL_IDEMPOTENCY_TTL_SECONDS`.

Recommended staging value:

```env
SIGNAL_IDEMPOTENCY_TTL_SECONDS=900
```

Keep the SQL duplicate check as fallback, but treat Redis availability as required for production.

## 7. CI/CD

The GitHub Actions workflow runs:

- backend pytest
- frontend production build
- Go execution-engine tests and benchmarks

Add deploy jobs only after choosing the hosting target. Keep deploy credentials in GitHub Environments or the hosting provider secret store.

## 8. Real Broker Demo Testing Only

Real execution stays disabled unless:

```env
ENABLE_REAL_EXECUTION=true
```

Before any real-money broker connection:

- use a demo broker account only
- keep lot sizes minimal
- verify SL/TP on every order
- add per-user source allowlists
- run a failure-mode test plan
- require manual approval for enabling real execution

## 9. Security Review

Before live users:

- rotate all shared tokens
- enforce HTTPS
- use strong `JWT_SECRET`
- restrict CORS to the frontend domain
- enable rate limiting
- add source allowlisting
- review logs for token leakage
- add audit retention policy
- confirm no real execution in default config

## 10. Terms And Risk Disclaimers

The app must clearly state:

- mock mode is default
- trading automation can lose money
- no guaranteed profit
- latency depends on Telegram, network, broker, and venue
- real execution requires careful testing
- users are responsible for their risk settings
