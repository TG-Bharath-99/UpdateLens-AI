"""Immediate descriptive comparisons with independent statistical evidence."""
import csv
import io
import json
from .stats import compare, clean, context
from .model import analyze

METRICS = {
    "cpu":("CPU","%"), "ram":("RAM","%"), "battery":("Battery level","%"),
    "watts":("Discharge","W"), "boot":("Last logged boot","s"),
    "processes":("Processes","count"), "active":("Active process names","count"),
    "uptime":("Uptime","s"), "memory":("Installed memory","GiB"),
}
CONFIG = ("model","processor","os","build","driverSource","plan","charging","ac",
          "indexing","antivirus","updating")


def pair(rows,events,db,root,before,after):
    selected = [r for r in rows if r["time"] in (before,after)]
    if before>=after or len(selected)!=2:
        raise ValueError("Choose two different snapshots in chronological order.")
    a,b = selected
    from .workflow import sessions
    linked = [s for s in sessions(db) if s["pre"]==before and s["post"]==after and not s.get("invalid")]
    changes = [e for e in events if before<e["time"]<=after]
    installs = [e for e in changes if e["kind"]=="Windows"]
    warnings = []
    configs = {k:[a.get(k),b.get(k)] for k in CONFIG}
    comparable = clean(a) and clean(b) and context(a)==context(b)
    if not comparable:
        warnings.append("Operating conditions differ or include startup or maintenance activity.")
    if any(None in configs[k] for k in ("ac","plan","charging")):
        warnings.append("Power context is incomplete.")
    if any(configs[k][0]!=configs[k][1] for k in ("charging","model","processor")):
        comparable = False
        warnings.append("Charging or hardware differs.")
    if len(installs)>1 or len(linked)>1:
        warnings.append("Multiple updates overlap. Their individual effects cannot be separated.")
    if any(not s.get("installed") for s in linked):
        warnings.append("Selected installation unverified. This is a descriptive comparison only.")
    if not a.get("source") or not b.get("source"):
        warnings.append("Windows installation history was unavailable at one or both readings.")
    if after-b["uptime"]<=before:
        warnings.append("No intervening reboot indicated. Boot readings may describe the same startup.")
    inventories = {t:json.loads(v) for t,v in db.execute(
        "SELECT t,body FROM versions WHERE t IN (?,?)",(before,after))}
    drivers = None
    if len(inventories)==2 and a.get("driverSource")==b.get("driverSource"):
        old,new = inventories[before],inventories[after]
        drivers = {k:[old.get(k),new.get(k)] for k in sorted(old.keys()|new.keys())
                   if old.get(k)!=new.get(k)}
    else:
        warnings.append("Comparable driver inventories unavailable. See recorded changes.")
    metrics = []
    for key,(label,unit) in METRICS.items():
        x,y = a.get(key),b.get(key)
        d = None if x is None or y is None else round(y-x,4)
        metrics.append(dict(key=key,label=label,unit=unit,before=x,after=y,delta=d,
                            absolute=abs(d) if d is not None else None,
                            points=d if unit=="%" else None,
                            relative=round(100*d/x,2) if x and d is not None else None,
                            direction="Missing" if d is None else "Unchanged" if d==0
                            else "Higher" if d>0 else "Lower"))
    missing = [m["label"] for m in metrics if m["delta"] is None]
    if missing:
        warnings.append("No difference calculated for "+", ".join(missing)+".")
    evidence = [dict(title=s["item"]["title"],**compare(rows,s["installed"]["time"]))
                for s in linked if s.get("installed")]
    if not linked:
        evidence = [dict(title=e["title"],**compare(rows,e["time"])) for e in installs]
    tips = ["Repeat under the same workload and power plan. Two readings cannot establish cause."]
    if not comparable:
        tips.append("Let startup and maintenance finish before taking another reading.")
    if any(e["label"]=="Persistent Degradation" for e in evidence):
        tips.append("Review Microsoft known issues and background workload before considering changes.")
    model = analyze([r for r in rows if r["time"]<=after],events,root) if (root/"forest.joblib").exists() else {"status":"No trained baseline"}
    return dict(before=a,after=b,sessions=linked,events=changes,metrics=metrics,configuration=configs,
                drivers=drivers,comparable=comparable,warnings=warnings,recommendations=tips,
                evidence=evidence,model=model)


def export_csv(report):
    stream = io.StringIO()
    writer = csv.writer(stream)
    def write(*values):
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@"))
                         else v for v in values])
    write("Metric","Before","After","Unit","Signed change","Absolute change","Points","Relative %","Observation")
    write("UTC epoch",report["before"]["time"],report["after"]["time"])
    for m in report["metrics"]:
        write(*(m[k] for k in ("label","before","after","unit","delta","absolute","points","relative","direction")))
    for section in ("configuration","drivers"):
        for name,values in (report[section] or {}).items():
            write(name,*values,section)
    for section in ("sessions","events","warnings","recommendations","evidence","model"):
        values = report[section] if section!="model" else [report[section]]
        for value in values:
            write(section,value if isinstance(value,str) else json.dumps(value))
    return stream.getvalue()
