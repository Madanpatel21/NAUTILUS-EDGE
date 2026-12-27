# Database schema
Default engine: SQLite (edge); deployed engine: PostgreSQL 16 (compose). Same logical schema.

```sql
CREATE TABLE telemetry (
  id      INTEGER PRIMARY KEY,        -- BIGSERIAL on Postgres
  ts      REAL NOT NULL,              -- epoch seconds (DOUBLE PRECISION on Postgres)
  device  TEXT NOT NULL,
  payload TEXT NOT NULL               -- JSON snapshot of twin state (JSONB on Postgres)
);
CREATE TABLE events (
  id      INTEGER PRIMARY KEY,
  ts      REAL NOT NULL,
  device  TEXT NOT NULL,
  event   TEXT NOT NULL,              -- TEMP_HIGH | VIB_HIGH | SENSOR_DISCONNECTED
  detail  TEXT                        -- JSON state at raise time
);
```
Indexes (Postgres deployment): `CREATE INDEX ON telemetry(device, ts); CREATE INDEX ON events(device, ts);`
Retention: gateway buffers locally with store-and-forward; backend keeps a rolling window (in-memory history capped, DB rows pruned by policy job — TODO for fleet scale).
Access: `backend/app/persistence.py` (`SQLiteStore`, `PostgresStore`), selected by `NAUTILUS_DB_URL`.
