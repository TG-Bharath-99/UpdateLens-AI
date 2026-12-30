"""State transitions shared by the HTTP API and the sample transaction."""
import json
import re
import time

from pydantic import BaseModel, Field

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans(id INTEGER PRIMARY KEY, body TEXT);
CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, body TEXT);
CREATE TABLE IF NOT EXISTS versions(t INTEGER PRIMARY KEY, body TEXT);
"""


class Offer(BaseModel):
    uid: str = Field(pattern=r"^[\w-]{1,100}$")
    title: str = Field(min_length=1,max_length=2048)
    revision: int | None = None
    version: str | None = None
    kb: list[str] = []
    categories: list[str] = []
    restart: str | None = None
    size: int | None = Field(None,ge=0)
    links: list[str | None] = []
    description: str | None = None
    notes: dict[str,str] = {}


class Scan(BaseModel):
    items: list[Offer] | None = None
    error: str | None = None


def assess(item):
    """Operational precautions, never a failure likelihood."""
    text = " ".join([item["title"], *item["categories"]])
    if re.search(r"\b(firmware|bios|uefi)\b",text,re.I):
        return "High","Firmware changes warrant vendor-specific recovery planning."
    if re.search(r"driver|preview|feature update",text,re.I):
        return "Moderate","Driver, preview or feature update. Review compatibility first."
    if item["restart"] in ("Required","May be required"):
        return "Moderate","Windows reports a required or possible restart."
    if item["restart"]=="Never" and re.search(r"definition update|security intelligence",text,re.I):
        return "Low","Definition update with no restart reported."
    return "Unknown","Insufficient metadata for an operational risk rule."


def prepare(offer):
    item = offer.model_dump()
    item["kb"] = [k for k in item["kb"] if re.fullmatch(r"KB\d{4,10}",k)]
    links = ["https://support.microsoft.com/help/"+k[2:] for k in item["kb"]]
    for link in item["links"]:
        if link and re.match(r"^https://(?:[\w-]+\.)*microsoft\.com/",link,re.I):
            links.append(link)
    item["links"] = list(dict.fromkeys(links))
    item["risk"],item["reason"] = assess(item)
    return item


def state(db):
    record = db.execute("SELECT body FROM scans WHERE id=1").fetchone()
    return json.loads(record[0]) if record else {"items":[],"last":None,"attempt":0}


def refresh(db, result=None):
    current = state(db)
    now = int(time.time())
    if result is None:
        current["queued"] = True
    else:
        current.update(queued=False,attempt=now,error=result.error)
        if result.items is not None and not result.error:
            current.update(last=now,items=[prepare(i) for i in result.items])
        else:
            current["error"] = result.error or "No scan result"
    db.execute("INSERT OR REPLACE INTO scans VALUES(1,?)",(json.dumps(current),))


def sessions(db):
    return [dict(json.loads(body),id=i) for i,body in
            db.execute("SELECT id,body FROM sessions ORDER BY id DESC")]


def persist(db,s):
    db.execute("UPDATE sessions SET body=? WHERE id=?",(json.dumps(s),s["id"]))


def request_snapshot(db, uid=None, session=None, unverified=False):
    existing = sessions(db)
    if uid:
        item = next((i for i in state(db)["items"] if i["uid"]==uid),None)
        if not item or item.get("installed") or any(s["item"]["uid"]==uid and not s.get("post")
                and not s.get("invalid") for s in existing):
            raise ValueError("Offer unavailable or session already active")
        db.execute("INSERT INTO sessions(body) VALUES(?)",(json.dumps({
            "item":item,"request":"pre","requested":int(time.time()),"scan":state(db)["last"],
            "pre":None,"post":None}),))
    else:
        s = next((v for v in existing if v["id"]==session),None)
        if not s or not s["pre"] or s["post"] or (not s.get("installed") and not unverified):
            raise ValueError("Check the session or explicitly choose unverified capture")
        s.update(request="post",requested=int(time.time()))
        persist(db,s)


def matches(item,u):
    if u.get("uid"):
        return item["uid"].lower()==u["uid"].lower()
    return u["title"].strip().casefold()==item["title"].strip().casefold()


def associate(db,t,updates):
    current = state(db)
    changed = False
    for item in current["items"]:
        if not item.get("installed") and any(matches(item,u) and current["last"]<=u["time"]<=t for u in updates):
            item["installed"] = True
            changed = True
    if changed:
        db.execute("UPDATE scans SET body=? WHERE id=1",(json.dumps(current),))
    for s in sessions(db):
        if s.get("invalid") or (s["post"] and s.get("installed")):
            continue
        match = next((u for u in reversed(updates) if matches(s["item"],u)
                      and s.get("scan",s["requested"]) <= u["time"] <= (s["post"] or t)),None)
        if match:
            if not s["pre"] or match["time"]<=s["pre"]:
                s.update(invalid=True,request=None)
            else:
                s["installed"]=match
        if s.get("request") and t>=s["requested"] and t>(s["pre"] or 0):
            s[s["request"]]=t
            s["request"]=None
        persist(db,s)
