# UpdateLens AI
**Intelligent Device Update Impact Analyzer**

Measure. Compare. Understand every update.

A Windows 10/11 dashboard for investigating resource usage around Windows updates, build changes and driver revisions. Telemetry stays local. The native agent queries the configured Windows update service and Microsoft Support for update details. An association is a reason to investigate. Timing alone cannot establish causation.

## Start
Use a private, writable folder and Python 3.14 x64 with the Windows py launcher. A Git checkout also needs Node 22.23+ and npm. The release ZIP includes a compiled dashboard. Run from PowerShell in the extracted folder.

~~~powershell
.\setup.ps1
.\start.ps1
~~~

With Docker Desktop running Linux containers and Engine access available to PowerShell, open http://127.0.0.1:8766. With the engine offline, the native fallback uses http://127.0.0.1:8765. Force that mode with **.\start.ps1 -Native**. Run **.\stop.ps1** from another terminal to shut down.

## Compare an update
1. Open **Available Updates**. Select **Check for Updates** or wait for the initial search. Expand the official information to review the available description, partial KB excerpts, source links and general precautions.
2. Select **Capture pre-update snapshot** on the offer. Wait for a saved Before timestamp. Repeat for any other updates you plan to install together.
3. If you decide to proceed, use Windows Settings yourself. The app has no installation controls.
4. After restarting, launch the same installation in the same mode. Open **Available Updates**. A new reading checks installation history. If history cannot confirm the installation, a manually requested after reading remains explicitly unverified.
5. Capture the post-update reading. The impact report opens when saved. Return through **View impact report** at any time.
6. For an independent comparison, open **Snapshot Comparison** and choose any two saved readings or the latest two. Use the report's JSON or CSV button for that pair. Higher and lower readings describe differences. Long-term impact uses separate matched observations.

## Demonstration
1. Wait for the initial Windows reading. Check the collection details for missing sources.
2. Take another snapshot. Hover over the history chart to inspect measurements.
3. Select a Windows, driver or build entry in Update history. Older updates can lack baseline data. Compare percentages only where the app found matching observations.
4. Open ML insights to review eligibility. Training requires representative local history and a deliberate click.
5. Switch themes and export JSON or CSV under Settings. JSON includes the selected comparison and model summary. CSV contains snapshots and events.

## Repository guide
- **agent/** holds the Windows-only psutil and PowerShell probes and loopback client.
- **backend/** holds FastAPI, SQLite, statistical analysis and model training.
- **ui/** holds React, TypeScript, Tailwind, Recharts and the nginx configuration.
- **tests/** holds synthetic fixtures. PowerShell launchers and Compose live at the root.

See [deployment](DEPLOYMENT.md), [design](ARCHITECTURE.md), [methodology](ML_METHODOLOGY.md), [requirements](REQUIREMENTS.md), [test results](TEST_REPORT.md), [limitations](LIMITATIONS.md) and [verification](FINAL_VERIFICATION.md).

## Verification
Run **docker version** and check for a Server section before testing Docker. With the launcher stopped, run **.\verify-docker.ps1**. If engine access is denied, native mode is available. This release passed native testing. Docker runtime verification and full Edge testing are pending. See [release status](FINAL_VERIFICATION.md).
