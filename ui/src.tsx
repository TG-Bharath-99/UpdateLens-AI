import { Available, Comparison } from "./Workflow";
import { RefreshCw, ChartColumn } from "lucide-react";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Layers,
  BrainCircuit,
  Settings,
  ScanLine,
  Camera,
  Cpu,
  MemoryStick,
  Battery,
  Clock3,
  Monitor,
  Download,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { duration, display } from "./format.mjs";
import "./style.css";

type Row = { time: number; cpu: number; ram: number; [key: string]: any };
type Change = { id: number; time: number; title: string; kind: string };
type Report = {
  rows: Row[];
  events: Change[];
  selected: Change;
  drivers: Record<string, string>;
  comparison: any;
  model: any;
  pending: boolean;
  scan: any;
  sessions: any[];
};
const date = (t: number) => new Date(t * 1000).toLocaleString();
const pages = [
  "Overview",
  "Available Updates",
  "Update History",
  "Snapshot Comparison",
  "ML Insights",
  "Settings",
];
const icons = [
  Activity,
  RefreshCw,
  Layers,
  ChartColumn,
  BrainCircuit,
  Settings,
];
async function api(path: string, post = false) {
  const response = await fetch(
    "/api/" + path,
    post ? { method: "POST", headers: { "X-Lens": "dashboard" } } : {},
  );
  if (!response.ok) throw Error("Service error " + response.status);
  return response.json();
}
function App() {
  const [pair, choose] = useState<number[]>([]);
  const [page, go] = useState(0),
    [data, set] = useState<Report>(),
    [id, select] = useState(0);
  const [error, warn] = useState(""),
    [busy, wait] = useState(false),
    [filter, filterBy] = useState("All");
  const [dark, theme] = useState(localStorage.theme === "dark"),
    [limit, range] = useState(96);
  const path = "report?event=" + id;
  useEffect(() => {
    let alive = true;
    async function reload() {
      try {
        const next = await api(path);
        if (alive) {
          set(next);
          warn("");
        }
      } catch {
        if (alive) warn("Cannot reach the local backend. Check the launcher.");
      }
    }
    reload();
    const timer = setInterval(
      reload,
      data?.pending || data?.scan.running ? 2000 : 15000,
    );
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [id, data?.pending, data?.scan.running]);
  async function action(name: string) {
    wait(true);
    try {
      await api(name, true);
      set(await api(path));
    } catch {
      warn("Request failed. Check the local service.");
    } finally {
      wait(false);
    }
  }
  const r = data?.rows.at(-1),
    c = data?.comparison,
    m = data?.model;
  const history = data?.rows.slice(-limit);
  const impact = (
    <section>
      <small>UPDATE IMPACT</small>
      <h2>{c?.label || "Awaiting an update"}</h2>
      <p>{data?.selected?.title}</p>
      <p>
        {c?.reason || "Capture snapshots regularly to establish a baseline."}
      </p>
      {c && (
        <>
          <b>
            {c.before} before · {c.after} after
          </b>
          {c.metrics.cpu && (
            <table>
              <thead>
                <tr>
                  {["Metric", "Before", "After", "Change", "MAD"].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Object.entries(c.metrics).map(([k, v]: [string, any]) => (
                  <tr key={k}>
                    <td>{k.toUpperCase()}</td>
                    <td>{v.before.toFixed(1)}%</td>
                    <td>{v.after.toFixed(1)}%</td>
                    <td>{display(v.percent, "%")}</td>
                    <td>{v.mad.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p>
            Timing alone cannot establish cause. Compare similar workloads after
            maintenance finishes.
          </p>
        </>
      )}
    </section>
  );
  const model = (
    <section>
      <small>ISOLATION FOREST</small>
      <h2>{m?.status}</h2>
      <progress max={500} value={m?.count || 0} />
      <p>
        {m?.count} eligible samples · {m?.sessions} sessions · {m?.days} days
      </p>
      <p>
        Initial target 500–1,000. Statistics remain available during collection.
      </p>
      {m?.version && (
        <>
          <b>
            Model v{m.version} · {m.flagged} of {m.held} holdout readings
            flagged
          </b>
          {m.score != null && (
            <>
              <p>
                Decision score {m.score} · Negative indicates unusual activity.
              </p>
              <h3>Difference from training median</h3>
              {Object.entries(m.deviations).map(([k, v]) => (
                <p key={k}>
                  {k} · {String(v)}
                </p>
              ))}
            </>
          )}
        </>
      )}
      {page === 4 ? (
        <>
          <p>
            Needs seven days, three substantial sessions, varied CPU and RAM and
            two activity bands. Review your history for typical operation before
            training.
          </p>
          <button disabled={!m?.ready || busy} onClick={() => action("train")}>
            Train on local history
          </button>
        </>
      ) : (
        <button className="link" onClick={() => go(4)}>
          Review model →
        </button>
      )}
    </section>
  );
  return (
    <div className={dark ? "dark" : ""}>
      <aside>
        <strong>
          <ScanLine /> UpdateLens <em>AI</em>
        </strong>
        <nav>
          {pages.map((name, i) => {
            const Icon = icons[i];
            return (
              <button
                key={name}
                className={page === i ? "chosen" : ""}
                onClick={() => {
                  choose([]);
                  go(i);
                }}
              >
                <Icon />
                {name}
              </button>
            );
          })}
        </nav>
        <footer>
          LOCAL STORAGE
          <br />
          Windows host · SQLite
        </footer>
      </aside>
      <main>
        <header>
          <div>
            <small>DEVICE INTELLIGENCE</small>
            <h1>{pages[page]}</h1>
          </div>
          <button
            disabled={busy || data?.pending}
            onClick={() => action("capture")}
          >
            <Camera />
            {data?.pending ? "Collecting…" : "Take snapshot"}
          </button>
        </header>
        {error && <p role="alert">{error}</p>}
        {!data && !error && <p>Loading local history…</p>}
        {data?.pending && (
          <p>
            Waiting for the Windows agent. Check that it is running if this
            takes over a minute.
          </p>
        )}
        {data &&
          page === 0 &&
          (!r ? (
            <section>Waiting for your first Windows snapshot.</section>
          ) : (
            <>
              <div className="device">
                <Monitor />
                <div>
                  <b>{r.model || "Windows device"}</b>
                  <p>
                    {r.processor} · {r.memory} GB · {r.os} · {r.build}
                  </p>
                </div>
                <span>
                  Host snapshot
                  <br />
                  {date(r.time)}
                </span>
              </div>
              <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
                {[
                  [
                    Cpu,
                    "CPU usage",
                    display(r.cpu, "%"),
                    r.active + " active process names",
                  ],
                  [
                    MemoryStick,
                    "RAM usage",
                    display(r.ram, "%"),
                    r.processes + " processes",
                  ],
                  [
                    Battery,
                    "Battery",
                    display(r.battery, "%"),
                    r.ac == null
                      ? "AC unknown"
                      : r.ac
                        ? "Plugged in"
                        : "On battery",
                  ],
                  [
                    Clock3,
                    "Uptime",
                    duration(r.uptime),
                    r.plan || "Plan unavailable",
                  ],
                ].map(([Icon, title, value, sub]: any) => (
                  <section key={title}>
                    <h3>
                      <Icon />
                      {title}
                    </h3>
                    <h2>{value}</h2>
                    <p>{sub}</p>
                  </section>
                ))}
              </div>
              <section>
                <header>
                  <h3>Performance history</h3>
                  <select
                    aria-label="History length"
                    value={limit}
                    onChange={(e) => range(+e.target.value)}
                  >
                    {[24, 96, 672].map((n) => (
                      <option key={n} value={n}>
                        Last {n} readings
                      </option>
                    ))}
                  </select>
                </header>
                <p>
                  <b>● CPU</b>　<span style={{ color: "#9273f8" }}>● RAM</span>
                  　 · {data.rows.length} snapshots
                </p>
                <ResponsiveContainer width="100%" height={235}>
                  <AreaChart data={history}>
                    <CartesianGrid
                      vertical={false}
                      strokeDasharray="4 5"
                      stroke="#8794ae44"
                    />
                    <XAxis
                      dataKey="time"
                      tickFormatter={date}
                      minTickGap={50}
                      fontSize={11}
                    />
                    <YAxis
                      width={40}
                      domain={[0, 100]}
                      unit="%"
                      fontSize={11}
                    />
                    <Tooltip
                      labelFormatter={(v) => date(Number(v))}
                      contentStyle={{ color: "#142238" }}
                    />
                    {["cpu", "ram"].map((k, i) => (
                      <Area
                        key={k}
                        dataKey={k}
                        stroke={i ? "#9273f8" : "#08aa91"}
                        fill={i ? "#9273f8" : "#08aa91"}
                        fillOpacity={0.09}
                        strokeWidth={2.5}
                        dot={history!.length < 10}
                        isAnimationActive={false}
                      />
                    ))}
                  </AreaChart>
                </ResponsiveContainer>
              </section>
              <div className="grid lg:grid-cols-2 gap-4">
                {impact}
                {model}
              </div>
              <section>
                <h3>Collection details</h3>
                <div className="grid sm:grid-cols-3 gap-2">
                  {Object.entries({
                    "Update source": r.source,
                    "Driver source": r.driverSource,
                    "Driver count": r.driverCount,
                    "Last logged boot": display(r.boot, " s"),
                    Discharge: display(r.watts, " W"),
                    Charging: r.charging,
                    Indexing: r.indexing,
                    "Antivirus activity": r.antivirus,
                    "Update activity": r.updating,
                  }).map(([k, v]) => (
                    <p key={k}>
                      {k} · {display(v)}
                    </p>
                  ))}
                </div>
              </section>
            </>
          ))}
        {data && page === 1 && (
          <Available
            data={data}
            action={action}
            busy={busy}
            open={(a: number, b: number) => {
              choose([a, b]);
              go(3);
            }}
          />
        )}
        {data && page === 3 && <Comparison data={data} initial={pair} />}
        {data && page === 2 && (
          <>
            {impact}
            <section>
              <header>
                <h3>Detected changes</h3>
                <select
                  aria-label="Change type"
                  value={filter}
                  onChange={(e) => filterBy(e.target.value)}
                >
                  {["All", "Windows", "Driver", "Build"].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </header>
              {data.events
                .filter((e) => filter === "All" || filter === e.kind)
                .map((e) => (
                  <button
                    className={
                      "event " + (data.selected?.id === e.id ? "selected" : "")
                    }
                    key={e.id}
                    onClick={() => {
                      select(e.id);
                      window.scrollTo(0, 0);
                    }}
                  >
                    <small>
                      {e.kind} · {date(e.time)}
                    </small>
                    {e.title}
                  </button>
                ))}
              {!data.events.some(
                (e) => filter === "All" || filter === e.kind,
              ) && <p>No matching records.</p>}
            </section>
            <section>
              <details>
                <summary>
                  Last available driver inventory (
                  {Object.keys(data.drivers).length})
                </summary>
                {Object.entries(data.drivers).map(([k, v]) => (
                  <p key={k}>
                    {k} · {v}
                  </p>
                ))}
              </details>
            </section>
          </>
        )}
        {data && page === 4 && model}
        {page === 5 && (
          <section>
            <h3>Appearance</h3>
            <button
              onClick={() => {
                localStorage.theme = dark ? "light" : "dark";
                theme(!dark);
              }}
            >
              {dark ? "Light" : "Dark"} mode
            </button>
            <h3 className="mt-8">Local reports</h3>
            <p>
              Ordinary snapshots expire after 90 days and events after one year.
              Update sessions keep their linked readings and driver inventories.
              Reports include hardware details. Keep them private.
            </p>
            <div className="flex gap-4">
              <a download="lens.json" href={"/api/" + path}>
                <Download />
                JSON
              </a>
              <a href="/api/report.csv">
                <Download />
                CSV
              </a>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
