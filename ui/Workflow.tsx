import React, { useState, useEffect } from "react";
import {
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { display } from "./format.mjs";

const date = (t: number) => (t ? new Date(t * 1000).toLocaleString() : "Never");
const names: Record<string, string> = {
  model: "Device",
  processor: "Processor",
  os: "Operating system",
  build: "Windows build",
  driverSource: "Driver source",
  plan: "Power plan",
  charging: "Charging",
  ac: "AC connected",
  indexing: "Indexing",
  antivirus: "Antivirus activity",
  updating: "Update activity",
};

function Information({ item: i }: any) {
  return (
    <>
      <h3>{i.title}</h3>
      <p>
        {i.kb.join(", ") || "KB unavailable"} ·{" "}
        {i.categories.join(" / ") || "Category unavailable"}
      </p>
      <p>
        Version {display(i.version)} · Catalog revision {display(i.revision)} ·
        Restart {display(i.restart)} · Maximum download{" "}
        {i.size ? (i.size / 1048576).toFixed(2) + " MiB" : "Unavailable"}
      </p>
      <div className="risk">
        <b>{i.risk} operational risk</b>
        <p>
          {i.reason} This rule estimates preparation needs, not the chance of
          failure. Check the source for device-specific issues.
        </p>
      </div>
      <details className="notes">
        <summary>Official information and precautions</summary>
        <p>
          <b>Windows Update Agent description</b>
        </p>
        <p>{i.description || "No publisher description returned."}</p>
        <p>
          <b>Microsoft Support excerpts</b> · Partial text for the first KB.
          Review the full article for scope and current status.
        </p>
        {[
          "Benefits and changes",
          "Security",
          "Fixes",
          "Known issues",
          "Compatibility",
          "Prerequisites",
        ].map((k) => (
          <p key={k}>
            <b>{k}</b> · {i.notes[k] || "No verified excerpt available"}
          </p>
        ))}
        {i.links.length ? (
          i.links.map((l: string, n: number) => (
            <a
              className="link"
              key={l}
              href={l}
              target="_blank"
              rel="noreferrer"
            >
              Microsoft documentation {n + 1} ↗
            </a>
          ))
        ) : (
          <p>No direct Microsoft article supplied.</p>
        )}
        <a
          className="link"
          target="_blank"
          rel="noreferrer"
          href={
            "https://www.catalog.update.microsoft.com/Search.aspx?q=" +
            encodeURIComponent(i.uid)
          }
        >
          Search Microsoft Update Catalog ↗
        </a>
        <b>General precautions</b>
        <p>
          Save work, confirm backups, connect power and review compatibility and
          restart requirements. Missing notes do not imply there are no issues.
        </p>
      </details>
    </>
  );
}

export function Available({ data, action, busy, open }: any) {
  const { scan, sessions } = data;
  const [requested, track] = useState<number>();
  useEffect(() => {
    const complete = sessions.find(
      (s: any) => s.id === requested && s.post && !s.invalid,
    );
    if (complete) open(complete.pre, complete.post);
  }, [sessions, requested]);
  return (
    <>
      <section>
        <header>
          <div>
            <small>WINDOWS UPDATE AGENT</small>
            <h3>Last successful scan · {date(scan.last)}</h3>
          </div>
          <button
            disabled={busy || scan.running}
            onClick={() => action("scan")}
          >
            {scan.running ? "Scan pending…" : "Check for Updates"}
          </button>
        </header>
        <p>
          Read-only search every six hours while running. Microsoft Support
          lookups use the KB number. Install manually in Windows Settings after
          your before snapshot is saved.
        </p>
        {scan.error && (
          <p role="alert">{scan.error} Earlier results may be stale.</p>
        )}
        {!scan.items.length && (
          <p>
            {scan.last
              ? "No offers at the last successful scan."
              : "Waiting for the Windows agent to complete its first search."}
          </p>
        )}
      </section>
      {sessions.length > 0 && (
        <section>
          <h3>Update sessions</h3>
          {sessions.map((s: any) => (
            <div className="step" key={s.id}>
              <b>{s.item.title}</b>
              <p>
                {s.invalid
                  ? "Installation preceded capture. No valid baseline."
                  : s.request
                    ? "Waiting for " + s.request + "-update snapshot…"
                    : s.installed
                      ? "Installation detected · " + date(s.installed.time)
                      : s.post
                        ? "Installation unverified"
                        : "Install through Windows, then return here. Take a snapshot to refresh history."}
              </p>
              {s.pre && (
                <p>
                  Before · {date(s.pre)}{" "}
                  {s.post && " / After · " + date(s.post)}
                </p>
              )}
              {s.pre && !s.post && !s.request && !s.invalid && (
                <button
                  disabled={busy || data.pending}
                  onClick={() => {
                    track(s.id);
                    action(
                      "session?session=" + s.id + "&unverified=" + !s.installed,
                    );
                  }}
                >
                  {s.installed
                    ? "Capture post-update snapshot"
                    : "Capture after manual installation (unverified)"}
                </button>
              )}
              {s.post && !s.invalid && (
                <button onClick={() => open(s.pre, s.post)}>
                  View impact report
                </button>
              )}
            </div>
          ))}
        </section>
      )}
      {scan.items.map((i: any) => (
        <section key={i.uid}>
          <small>
            {i.installed ? "INSTALLED SINCE SCAN" : "AVAILABLE AT LAST SCAN"}
          </small>
          <Information item={i} />
          {!i.installed && (
            <button
              disabled={
                busy ||
                data.pending ||
                sessions.some(
                  (s: any) => s.item.uid === i.uid && !s.post && !s.invalid,
                )
              }
              onClick={() => action("session?uid=" + encodeURIComponent(i.uid))}
            >
              Capture pre-update snapshot
            </button>
          )}
        </section>
      ))}
    </>
  );
}

function Changes({ values }: any) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Property</th>
            <th>Before</th>
            <th>After</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(values).map(([key, v]: [string, any]) => (
            <tr key={key}>
              <td>{names[key] || key}</td>
              <td>{display(v[0])}</td>
              <td>{display(v[1])}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Comparison({ data, initial }: any) {
  const rows = data.rows;
  const [pair, choose] = useState<number[]>(initial);
  const before = pair[0] || rows.at(-2)?.time,
    after = pair[1] || rows.at(-1)?.time;
  const [report, set] = useState<any>(),
    [error, warn] = useState("");
  const url = "/api/compare?before=" + before + "&after=" + after;
  useEffect(() => {
    let alive = true;
    set(undefined);
    warn("");
    if (before && after && before < after)
      fetch(url)
        .then((r) => {
          if (!r.ok) throw Error();
          return r.json();
        })
        .then((r) => {
          if (alive) set(r);
        })
        .catch(() => {
          if (alive) warn("Cannot load comparison. Check local service.");
        });
    return () => {
      alive = false;
    };
  }, [url, data.sessions.map((s: any) => s.installed?.time).join(",")]);
  if (rows.length < 2)
    return (
      <section>
        Take two snapshots to compare readings. No trained model is required.
      </section>
    );
  const r = report;
  return (
    <>
      <section>
        <header>
          <h3>Choose snapshots</h3>
          <button onClick={() => choose([])}>Last two snapshots</button>
        </header>
        <div className="grid md:grid-cols-2 gap-4">
          {["Before", "After"].map((l, i) => (
            <label key={l}>
              {l}
              <select
                className="block w-full"
                value={i ? after : before}
                onChange={(e) =>
                  choose(
                    i ? [before, +e.target.value] : [+e.target.value, after],
                  )
                }
              >
                {rows.map((row: any) => (
                  <option key={row.time} value={row.time}>
                    {date(row.time)}
                  </option>
                ))}
              </select>
            </label>
          ))}
        </div>
        {before >= after && <p>Choose an earlier before reading.</p>}
        {error && <p role="alert">{error}</p>}
      </section>
      {!r && !error && before < after && <p>Loading comparison…</p>}
      {r && (
        <>
          <section>
            <header>
              <div>
                <small>IMMEDIATE COMPARISON</small>
                <h2>Update impact report</h2>
              </div>
              <div className="flex gap-2">
                <a download="impact.json" href={url}>
                  JSON
                </a>
                <a href={url + "&csv_report=true"}>CSV</a>
              </div>
            </header>
            <p>
              {date(before)} → {date(after)}
            </p>
            {r.sessions.map((s: any) => (
              <Information key={s.id} item={s.item} />
            ))}
            <h3>Changes recorded between snapshots</h3>
            {r.events.length ? (
              r.events.map((e: any) => (
                <p key={e.id}>
                  {date(e.time)} · {e.kind} · {e.title}
                </p>
              ))
            ) : (
              <p>No recorded changes in this interval.</p>
            )}
            {r.warnings.map((w: string) => (
              <p className="risk" key={w}>
                {w}
              </p>
            ))}
          </section>
          <section>
            <h3>Resource use · %</h3>
            <ResponsiveContainer width="100%" height={245}>
              <BarChart data={r.metrics.slice(0, 3)}>
                <CartesianGrid vertical={false} stroke="#8293ac44" />
                <XAxis dataKey="label" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Legend />
                <Bar
                  dataKey="before"
                  name="Before"
                  fill="#9076eb"
                  maxBarSize={56}
                />
                <Bar
                  dataKey="after"
                  name="After"
                  fill="#0cb59e"
                  maxBarSize={56}
                />
              </BarChart>
            </ResponsiveContainer>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {[
                      "Metric",
                      "Before",
                      "After",
                      "Change",
                      "Absolute",
                      "Points",
                      "Relative",
                      "Observation",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {r.metrics.map((m: any) => (
                    <tr key={m.key}>
                      <td>
                        {m.label} ({m.unit})
                      </td>
                      {[
                        "before",
                        "after",
                        "delta",
                        "absolute",
                        "points",
                        "relative",
                        "direction",
                      ].map((k) => (
                        <td key={k}>
                          {m[k] == null
                            ? "—"
                            : m[k] + (k === "relative" ? "%" : "")}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Points show percentage-point changes. A dash indicates missing,
              undefined or inapplicable values. Higher or lower demand alone
              does not establish improvement or degradation.
            </p>
          </section>
          <section>
            <h3>Device and operating conditions</h3>
            <Changes values={r.configuration} />
            <h3 className="mt-6">Driver version changes</h3>
            {!r.drivers ? (
              <p>Inventory unavailable</p>
            ) : Object.keys(r.drivers).length ? (
              <Changes values={r.drivers} />
            ) : (
              <p>No changes detected.</p>
            )}
          </section>
          <section>
            <small>LONG-TERM EVIDENCE</small>
            <h3>Improvements and degradations</h3>
            {!r.evidence.length && (
              <p>No matched installation for long-term assessment.</p>
            )}
            {r.evidence.map((e: any, n: number) => (
              <div key={n}>
                <b>
                  {e.label} · {e.title}
                </b>
                <p>
                  {e.reason} {e.before} before / {e.after} after.
                </p>
              </div>
            ))}
            <h3>Isolation Forest · after reading</h3>
            <p>
              {r.model.status}{" "}
              {r.model.score != null && " · Decision score " + r.model.score}
            </p>
            {Object.entries(r.model.deviations || {}).map(([k, v]) => (
              <p key={k}>
                {k} vs training median · {String(v)}
              </p>
            ))}
            <h3>Recommendations</h3>
            {r.recommendations.map((v: string) => (
              <p key={v}>{v}</p>
            ))}
          </section>
        </>
      )}
    </>
  );
}
