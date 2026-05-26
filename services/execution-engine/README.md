# SignalFlow Low-Latency Execution Engine

This service is a warm, long-running hot-path execution component for SignalFlow.

The 2.5ms target is only for internal hot-path decision latency after a backend service has received a Telegram update. That target covers deterministic parsing, cached risk validation, duplicate detection, order request creation, and handoff to the execution adapter.

The target does not include Telegram delivery, internet routing, broker API latency, broker execution latency, slippage, or order fill time.

## Hot Path

`POST /hot-path/signal`

The hot path:

- avoids PostgreSQL reads and writes before adapter handoff
- avoids Celery/RQ before execution
- avoids AI/LLM parsing before execution
- uses precompiled deterministic parser rules
- uses in-memory risk settings cache by `user_id`
- uses in-memory idempotency for duplicate detection in this MVP
- defaults to the mock execution adapter
- emits stage timing metrics

If risk settings are missing from cache, the engine rejects safely instead of querying PostgreSQL.

## Cold Path

Cold-path tasks stay outside order handoff:

- PostgreSQL raw payload storage
- execution logs
- dashboard metric updates
- notifications
- analytics
- AI/manual review for unclear signals

## Cache Invalidation

Production should publish risk cache invalidation events through Redis whenever dashboard risk settings change. The execution engine should subscribe, reload the affected user settings outside the hot path, and update the in-memory cache.

This MVP includes HTTP cache helpers:

- `PUT /cache/risk/{user_id}`
- `POST /cache/invalidate/{user_id}`

The FastAPI backend publishes Redis invalidation messages and pushes fresh risk snapshots to `PUT /cache/risk/{user_id}` when `ENABLE_HOT_PATH_EXECUTION=true`. A production deployment can replace the HTTP push with a Redis subscriber plus a settings snapshot fetch that runs outside the hot path.

## Benchmarks

Run:

```bash
go test ./... -bench=. -benchmem
```

Targets:

- parser under 1ms for common signals
- parser + validation under 2.5ms p50
- full hot path with mock adapter under 5ms p50 locally

For production load tests, use k6 or vegeta against `/hot-path/signal` and report p50, p95, and p99 latency.

## Production Notes

- Run as a warm long-running service.
- Do not use cold-start serverless functions for the hot path.
- Deploy close to the broker/trading server region, not necessarily closest to the user.
- Keep PostgreSQL out of the execution path.
- Use Redis only for fast idempotency and cache event distribution.
- Use persistent broker connections where the broker API supports WebSocket/TCP sessions.
- Keep real execution behind `ENABLE_REAL_EXECUTION=true`.
- Mock mode remains the default.
