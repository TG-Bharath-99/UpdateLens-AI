import csv
import io
import os
import secrets
import time
from pathlib import Path
from threading import Event, Lock
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from .store import Sample, save, read
from .stats import compare
from .model import analyze
from contextlib import closing
from . import workflow, comparison
from .store import connect

root = Path(os.getenv("LENS_DATA","private/data"))
root.mkdir(parents=True,exist_ok=True)
token = os.environ["LENS_TOKEN"]
if len(token)<32:
    raise RuntimeError("Run setup first")
pending = Event()
lock = Lock()
app = FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.url.path.startswith("/api/agent"):
        if not secrets.compare_digest(request.headers.get("authorization","").encode(),
                                      ("Bearer "+token).encode()):
            return Response(status_code=401)
    elif request.method=="POST" and request.headers.get("x-lens")!="dashboard":
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response


@app.get("/api/health")
def health():
    return {"ok":True}


@app.get("/api/agent")
def job():
    with closing(connect(root)) as db:
        state = workflow.state(db)
        requested = any(s.get("request") for s in workflow.sessions(db))
    return {"capture":pending.is_set() or requested,
            "scan":bool(state.get("queued") or time.time()-state["attempt"]>=21600)}


@app.post("/api/agent/scan")
def scan_result(result: workflow.Scan):
    with closing(connect(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        workflow.refresh(db,result)
    return health()


@app.post("/api/scan")
def scan():
    with closing(connect(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        workflow.refresh(db)
    return health()


@app.post("/api/session")
def session(uid: str | None=None, session: int | None=None, unverified: bool=False):
    try:
        with closing(connect(root)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            workflow.request_snapshot(db,uid,session,unverified)
    except ValueError as exc:
        raise HTTPException(409,str(exc))
    return health()


@app.get("/api/compare")
def compare_pair(before: int, after: int, csv_report: bool=False):
    rows,events,_ = read(root)
    try:
        with closing(connect(root)) as db:
            result = comparison.pair(rows,events,db,root,before,after)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    if csv_report:
        return Response(comparison.export_csv(result),media_type="text/csv",
                        headers={"Content-Disposition":"attachment; filename=impact.csv"})
    return result


@app.post("/api/agent")
def ingest(sample: Sample):
    if abs(time.time()-sample.time)>300:
        raise HTTPException(422,"Stale observation")
    save(root,sample)
    pending.clear()
    return health()


@app.post("/api/capture")
def capture():
    pending.set()
    return health()


@app.post("/api/train")
def train():
    with lock:
        rows,events,_ = read(root)
        return analyze(rows,events,root,True)


@app.get("/api/report")
def report(event: int | None=None):
    rows,events,drivers = read(root)
    with closing(connect(root)) as db:
        scan = workflow.state(db)
        scan["running"] = bool(scan.get("queued") or time.time()-scan["attempt"]>=21600)
        history = workflow.sessions(db)
    selected = next((e for e in events if e["id"]==event),events[0] if events else None)
    return dict(rows=rows,events=events,drivers=drivers,selected=selected,
                comparison=compare(rows,selected["time"]) if selected else None,
                scan=scan,sessions=history,model=analyze(rows,events,root),
                pending=pending.is_set() or any(s.get("request") for s in history))


@app.get("/api/report.csv")
def export():
    rows,events,_ = read(root)
    stream = io.StringIO()
    writer = csv.writer(stream)
    fields = list(rows[0]) if rows else ["time"]
    writer.writerow(["kind","title",*fields])
    def safe(v):
        return "'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v
    for r in rows:
        writer.writerow(["Snapshot","",*(safe(r.get(k)) for k in fields)])
    for e in events:
        writer.writerow([e["kind"],safe(e["title"]),*(e.get(k) for k in fields)])
    return Response(stream.getvalue(),media_type="text/csv",
                    headers={"Content-Disposition":"attachment; filename=lens.csv"})


if Path("ui/dist").is_dir():
    app.mount("/",StaticFiles(directory="ui/dist",html=True))
