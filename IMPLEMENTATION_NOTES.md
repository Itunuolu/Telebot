# SignalFlow Implementation Notes

- Scope: all generated files live under `signalflow/`.
- Safety: execution defaults to `MOCK`; the MetaApi adapter is a guarded skeleton and refuses real execution unless `ENABLE_REAL_EXECUTION=true`.
- Backend: FastAPI, SQLAlchemy, Alembic, Celery, Redis, PostgreSQL, JWT auth.
- Frontend: Next.js App Router, TypeScript, Tailwind, React Query, Recharts, lightweight shadcn-style primitives.
- Verification: Python compileall passed. Full pytest/frontend build could not run in this environment because Python/Node package installation was blocked by DNS resolution failures.
- Follow-up hardening: frontend Docker build no longer assumes a lockfile, `public/` exists for standalone image copy, `REAL_DISABLED` is explicitly rejected, edited non-modify signals go to manual review, and Telegram timestamps are logged on ingestion.
- Local continuation: Docker Desktop could not be installed because winget/direct Docker download DNS failed. Backend deps installed, backend tests pass, frontend deps installed, frontend build passes on Next 16.2.6. A local backend is running on `127.0.0.1:8000`; a local frontend dev server is running on `127.0.0.1:3001` because port 3000 is occupied by another Node app titled RangeGuard.
- Low-latency extension: added Go execution engine under `services/execution-engine` with deterministic hot-path parser, in-memory risk cache, idempotency, mock adapter, timing metrics, and benchmark files. Go is not installed locally, so Go tests/benchmarks were not executed here. Backend dashboard latency metrics and frontend latency cards were added; backend tests and frontend build pass.
- Next-steps pass: Docker Desktop and Go installs are still blocked by winget/download DNS failures. Compose frontend host port changed to 3001. FastAPI can optionally call the Go hot path before cold-path persistence via `ENABLE_HOT_PATH_EXECUTION=true`, and persists hot-path results/logs/trades after adapter handoff. Risk settings and mock account updates push cache snapshots to the execution engine when hot-path mode is enabled.
