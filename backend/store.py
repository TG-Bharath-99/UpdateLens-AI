import json
import sqlite3
from contextlib import closing
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field
from . import workflow

Percent = Annotated[float, Field(ge=0, le=100)]


class Update(BaseModel):
    uid: str | None = None
    title: str = Field(min_length=1, max_length=1024)
    time: int = Field(gt=0)


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_max_length=1024)
    time: int = Field(gt=0)
    cpu: Percent
    ram: Percent
    battery: Percent | None = None
    ac: bool | None = None
    charging: bool | None = None
    boot: float | None = Field(None, gt=0)
    watts: float | None = Field(None, gt=0)
    uptime: int = Field(ge=0)
    processes: int = Field(gt=0)
    active: int = Field(ge=0)
    indexing: bool
    antivirus: bool
    updating: bool
    plan: str | None = None
    os: str
    build: str
    memory: float = Field(gt=0)
    model: str | None
    processor: str | None
    drivers: dict[str,str] | None = None
    driverSource: str | None = None
    updates: list[Update] | None = None
    source: str | None = None


def connect(root):
    db = sqlite3.connect(root/"lens.db",timeout=10)
    db.executescript(workflow.SCHEMA + """
        CREATE TABLE IF NOT EXISTS samples(t INTEGER PRIMARY KEY, body TEXT);
        CREATE TABLE IF NOT EXISTS events(t INTEGER, kind TEXT, title TEXT,
          UNIQUE(t,kind,title));
        CREATE TABLE IF NOT EXISTS inventory(name TEXT PRIMARY KEY, value TEXT);
    """)
    return db


def save(root, sample):
    data = sample.model_dump()
    t = data["time"]
    drivers = data.pop("drivers")
    updates = data.pop("updates")
    data["driverCount"] = len(drivers) if drivers else None
    with closing(connect(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        latest = db.execute("SELECT max(t) FROM samples").fetchone()[0]
        if latest and latest >= t:
            return
        def event(at, kind, title):
            db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?)",(at,kind,title))
        for u in updates or []:
            if u["time"] <= t:
                event(u["time"],"Windows",u["title"])
        last = db.execute("SELECT body FROM samples WHERE json_extract(body,'$.driverCount') IS NOT NULL ORDER BY t DESC LIMIT 1").fetchone()
        same_source = last and json.loads(last[0]).get("driverSource")==data["driverSource"]
        for name, value in [("Build",data["build"]),("Drivers",drivers)]:
            if not value:
                continue
            old = db.execute("SELECT value FROM inventory WHERE name=?",(name,)).fetchone()
            if old:
                prev = json.loads(old[0])
                if name == "Build" and prev != value:
                    event(t,name,f"{prev} → {value}")
                if name == "Drivers" and same_source:
                    for key in sorted(prev.keys() | value.keys()):
                        if prev.get(key) != value.get(key):
                            event(t,"Driver",f"{key} · {prev.get(key,'absent')} → {value.get(key,'absent')}")
            db.execute("INSERT OR REPLACE INTO inventory VALUES(?,?)",(name,json.dumps(value)))
        db.execute("INSERT INTO samples VALUES(?,?)",(t,json.dumps(data)))
        if drivers:
            db.execute("INSERT INTO versions VALUES(?,?)",(t,json.dumps(drivers)))
        workflow.associate(db,t,updates or [])
        db.execute("""DELETE FROM samples WHERE t < ? AND NOT EXISTS (
            SELECT 1 FROM sessions WHERE samples.t=json_extract(body,'$.pre')
            OR samples.t=json_extract(body,'$.post'))""",(t-90*86400,))
        db.execute("DELETE FROM versions WHERE t NOT IN (SELECT t FROM samples)")
        db.execute("DELETE FROM events WHERE t < ?",(t-365*86400,))


def read(root):
    with closing(connect(root)) as db:
        db.execute("BEGIN")
        rows = [json.loads(r[0]) for r in db.execute("SELECT body FROM samples ORDER BY t")]
        events = [dict(id=i,time=t,kind=k,title=v) for i,t,k,v in
                  db.execute("SELECT rowid,* FROM events ORDER BY t DESC,rowid DESC")]
        drivers = db.execute("SELECT value FROM inventory WHERE name='Drivers'").fetchone()
        return rows, events, json.loads(drivers[0]) if drivers else {}
