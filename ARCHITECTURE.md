# Architecture
```mermaid
flowchart LR
 Windows --> Probe[PowerShell and psutil]
 CLI --> Probe
 FastAPI --> Probe
 Probe --> SQLite
 SQLite --> Comparison
 SQLite --> Forest[Isolation Forest]
 Comparison --> FastAPI
 Forest --> FastAPI
 FastAPI --> React
```
One local database per installation. Snapshots use UTC epoch seconds with JSON metrics and context. Events have unique source identities, times and titles. Latest successful inventory is retained for differencing. A separate local model artifact stores training metadata and preprocessing. No remote service.

## Hybrid boundary
Windows agent -> authenticated HTTP on 127.0.0.1:8765 -> containerized FastAPI -> /data volume.
Browser -> 127.0.0.1:8766 -> nginx static React build and /api reverse proxy -> backend:8765.
The agent polls for manual requests every two seconds. Requests coalesce in a single backend process. Only the Windows process calls psutil or PowerShell. The agent refuses proxying and redirects. No container metrics enter training. Host checks, a custom dashboard write header and no cross-origin grants limit browser access. Native mode serves static files directly from FastAPI.

## Persistence verification
Only the authenticated Windows client submits real samples. Container tests run in a separate process with a test data root in /tmp. The synthetic model persistence check uses an independent, randomly named /data/verification-* directory across container recreation. Production reads only /data/forest.joblib. The launcher lock is held by the parent PowerShell process.

## Update sessions

~~~mermaid
flowchart LR
 Agent[Native Windows agent] --> WUA[Read-only online WUA search]
 Agent --> KB[Microsoft Support by KB]
 Agent -->|authenticated result| API
 API --> DB[(SQLite)]
 DB --> Sessions[Persistent capture requests]
 Sessions --> Agent
 DB --> Pair[Two-snapshot report]
 Pair --> Dashboard
~~~

The optional scan worker runs independently of telemetry. GET /api/agent returns capture and scan flags. POST /api/scan requests a refresh. Only the authenticated agent may POST /api/agent/scan. The scans table stores the last successful offers and most recent attempt. A failed search preserves earlier results.

POST /api/session?uid=... queues the before reading. POST /api/session?session=... queues the after reading. Explicit unverified=true permits a post capture when history is missing. Sessions keep the selected metadata, scan time, pending step, before and after epoch keys and any installation evidence. The agent matches successful entries by WUA identity, falling back to exact case-insensitive title only when the history identifier is absent. An installation at or before the first reading invalidates that baseline. The same SQLite transaction records the sample, versions inventory and session transition. Session-linked readings and their inventories are exempt from rolling cleanup.

GET /api/compare?before=...&after=... returns a detailed chronological pair. Add &csv_report=true for CSV. Historical versions missing from legacy snapshots are never reconstructed from the current inventory.
