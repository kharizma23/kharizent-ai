# Architectural Decision Log — KHARIZENT AI

## ADR-001: Exclusive KHARIZENT AI Identity & Personal Career Digital Twin Core
- **Date:** 2026-12-15
- **Decision:** Standardize every layer (UI, API, schemas, documentation, database name `kharizent_ai`) around KHARIZENT AI and the Personal Career Digital Twin (`Kharizent Twin`), eliminating any legacy branding.
- **Rationale:** Ensures cohesive academic and commercial SaaS positioning with a single central competency model.

## ADR-002: React 18 + Vite + Tailwind CSS + Recharts + React Flow (`@xyflow/react`)
- **Date:** 2026-12-15
- **Decision:** Pin React 18.3.1 with `@xyflow/react` v12 and `recharts` v2.15 rather than bleeding-edge React 19 release candidates.
- **Rationale:** Guarantees stable peer dependencies for charting and graph libraries while preserving strict TypeScript safety.

## ADR-003: Non-Blocking MongoDB Health Probe in Phase 1
- **Date:** 2026-12-15
- **Decision:** `MongoDBManager.check_health()` returns `not_configured` gracefully when `MONGODB_URI` is empty rather than crashing application startup.
- **Rationale:** Allows Phase 1 frontend/backend foundation verification in environments where local `mongod` is not yet installed, while keeping Phase 2 Atlas/local connection wiring ready.

## ADR-004: Deterministic Preview Computation & Explicit Demo Labeling
- **Date:** 2026-12-15
- **Decision:** Serve Phase 1 Twin preview data from FastAPI with real deterministic `calculate_next_move_priority` execution and mandatory `DEMO DATA` banners/badges.
- **Rationale:** Prevents misleading hardcoded frontend statistics while maintaining complete honesty about Phase 1 scope.
