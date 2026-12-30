# Limitations
- Docker engine execution, a clean second PC installation, scheduled logon, browser rendering and long-term field evaluation remain unverified.
- Windows permissions can hide CIM, event logs, discharge watts or charging state. The current active scheme approximates power mode. AC connection alone does not establish charging. Last logged boot duration may refer to an earlier boot.
- WUA queries the newest 200 history entries for successful installs. System event 19 is a fallback. Timestamp and title identify a Windows event. Different source timestamps can split one installation. Build and driver changes use first observation time. Several updates may share a window.
- Registry driver descriptions can include inactive entries and collapse identical names. Changing inventory source resets comparison. Activity flags infer maintenance from short CPU samples and a pending-file check. Other antivirus tools or pending updates may be missed.
- Each store assumes one PC. Frequent manual captures can inflate chart counts. Full history is fetched on refresh. SQLite retention runs on ingestion and model artifacts persist until replaced or removed.
- Native and Docker stores are separate. Authentication protects host ingestion. Other local users or programs able to reach loopback may read reports or request analysis. Use only on trusted devices.

The development session could see Docker Desktop processes but could not access the engine pipe. Full Edge and scheduled-task checks were also restricted. The native collection loop and cross-process synthetic reload were tested independently. No production model was trained.

## Offer and comparison limitations
The [WUA search](https://learn.microsoft.com/en-us/windows/win32/api/wuapi/nf-wuapi-iupdatesearcher-search) queries visible uninstalled updates from the configured service. Availability can change after a scan. A missing offer alone never proves installation. Product versions are extracted from explicit title patterns. WUA revision, maximum download bytes and restart behavior describe catalog metadata. Descriptions may be supplied by third-party publishers.

Microsoft Support excerpts cover the first KB only, require a matching article title or H1 and use English section heuristics. They may be incomplete, truncated or miscategorized. Open the source to check full context. Drivers often lack KBs. Absence of an excerpt cannot rule out issues. The advisor does not predict performance.

Multiple installations, title changes, missing history, fast startup and different workloads limit attribution. No real installation or Windows reboot was performed. Existing Windows history can age out after a year. Session-linked snapshots and driver maps remain in the local store beyond 90 days. Older readings lack per-snapshot driver maps.
