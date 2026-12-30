"""Synthetic fixtures only. No host capture or production storage."""
import os, time, secrets, shutil
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.stats import compare, metric, DAY
from backend.model import analyze
from backend.store import Sample, save, read

os.environ["LENS_TOKEN"]=secrets.token_hex(32)
os.environ["LENS_DATA"]="private/test-api"
from backend import api


@pytest.fixture
def folder(monkeypatch):
    target = Path("private")/secrets.token_hex(12)
    target.mkdir(parents=True)
    monkeypatch.setattr(api,"root",target)
    yield target
    shutil.rmtree(target)


def row(t,cpu=20):
    return dict(cpu=cpu,ram=50,active=4,processes=110,time=t,uptime=4000,ac=True,
                antivirus=False,indexing=False,updating=False,model="fixture",
                processor=None,os="fixture",build="1",memory=8)


@pytest.mark.parametrize("values,expected",[
    ([20]*5,"Stable"),([10]*5,"Improved"),([40]*5,"Persistent Degradation"),
    ([40,40,20,20,20],"Temporary Degradation"),([40,20,40,20,40],"Inconclusive")])
def test_comparison(values,expected):
    at = 20*DAY
    rows = [row(at-i*500) for i in range(6,0,-1)]
    rows += [row(at+100+i*DAY,v) for i,v in enumerate(values)]
    assert compare(rows,at)["label"]==expected
    rows[-1]["ac"]=False
    assert compare(rows,at)["label"]=="Inconclusive"


def test_missing():
    assert metric([0,0],[4])["percent"] is None
    assert compare([],0)["metrics"]=={}


def test_inventory(folder):
    for i in range(3):
        save(folder,Sample(**row(100+i),drivers={"demo":str(i>0)},updates=[dict(title="fix",time=80)]))
    assert len(read(folder)[1])==2
    save(folder,Sample(**row(400*DAY)))
    rows,events,drivers=read(folder)
    assert len(rows)==1 and not events and drivers=={"demo":"True"}


def test_http(folder):
    c=TestClient(api.app,base_url="http://localhost")
    h={"Authorization":"Bearer "+api.token}
    assert c.get("/api/agent").status_code==401
    assert c.get("/api/report",headers={"Host":"invalid.example"}).status_code==400
    assert c.post("/api/train").status_code==403
    assert c.post("/api/agent",json=row(int(time.time()))).status_code==401
    assert c.post("/api/agent",headers=h,json=row(1)).status_code==422
    assert c.post("/api/capture").status_code==403
    assert c.post("/api/capture",headers={"X-Lens":"dashboard"}).is_success
    assert c.get("/api/agent",headers=h).json()["capture"]
    t=int(time.time())
    assert c.post("/api/agent",headers=h,json=row(t,101)).status_code==422
    assert c.post("/api/agent",headers=h,json=row(t)).is_success
    report=c.get("/api/report").json()
    assert not report["pending"] and report["rows"][0]["battery"] is None
    assert "Snapshot" in c.get("/api/report.csv").text


def synthetic_rows():
    rows=[]
    for d in range(8):
        for i in range(80):
            t=DAY*(d+1)+i*600
            rows.append(dict(row(t,10+i%12),ram=40+i%8,active=i%10,
                             uptime=3600+i*600,processes=100+i%20))
    return rows


def test_forest(folder):
    rows = synthetic_rows()
    assert not analyze(rows[:490],[],folder,True)["ready"]
    assert not analyze([dict(r,active=2) for r in rows],[],folder,True)["ready"]
    model=analyze(rows,[],folder,True)
    assert model["held"]==128
    assert model["score"]==analyze(rows,[],folder)["score"]
    rows[-1].update(cpu=100,ram=99,processes=900,active=80,uptime=999999)
    assert analyze(rows,[],folder)["status"]=="Anomaly"

def test_scan_and_risk(folder):
    from backend.workflow import assess
    c = TestClient(api.app,base_url="http://localhost")
    agent = {"Authorization":"Bearer "+api.token}
    assert c.post("/api/scan",headers={"X-Lens":"dashboard"}).is_success
    assert c.get("/api/agent",headers=agent).json()["scan"]
    item = dict(title="Firmware",uid="fixture",kb=["KB123456"],links=["https://bad.invalid/"])
    assert c.post("/api/agent/scan",json={"items":[item]}).status_code==401
    assert c.post("/api/agent/scan",headers=agent,json={"items":[item]}).is_success
    first = c.get("/api/report").json()["scan"]
    assert first["items"][0]["risk"]=="High"
    assert first["items"][0]["links"]==["https://support.microsoft.com/help/123456"]
    assert c.post("/api/agent/scan",headers=agent,json={"error":"offline"}).is_success
    stale = c.get("/api/report").json()["scan"]
    assert stale["last"]==first["last"] and stale["items"]==first["items"] and stale["error"]
    for title,restart,expected in [("Driver",None,"Moderate"),("Definition update","Never","Low"),("Other",None,"Unknown")]:
        assert assess(dict(title=title,categories=[],restart=restart))[0]==expected


def test_session_reboot_pair(folder):
    c = TestClient(api.app,base_url="http://localhost")
    agent = {"Authorization":"Bearer "+api.token}
    headers = {"X-Lens":"dashboard"}
    item = dict(title="Fixture",uid="mock-id")
    c.post("/api/agent/scan",headers=agent,json={"items":[item]})
    assert c.post("/api/session?uid=mock-id",headers=headers).is_success
    assert c.post("/api/session?uid=mock-id",headers=headers).status_code==409
    t=int(time.time())+1
    save(folder,Sample(**row(t,0),driverSource="CIM",drivers={"Example":"1"}))
    session = c.get("/api/report").json()["sessions"][0]
    assert session["pre"]==t
    # Fresh SQLite connections and a fresh HTTP client simulate process restart.
    c = TestClient(api.app,base_url="http://localhost")
    installs = [dict(title="Updated title",uid="mock-id",time=t+5),dict(title="Other",time=t+6)]
    save(folder,Sample(**dict(row(t+10),uptime=2),updates=installs))
    assert c.get("/api/report").json()["sessions"][0]["installed"]["uid"]=="mock-id"
    assert c.post("/api/session?session=1",headers=headers).is_success
    save(folder,Sample(**dict(row(t+20,10),uptime=12,ram=55,build="2",ac=False),
                       driverSource="CIM",drivers={"Example":"2"}))
    assert c.get("/api/report").json()["sessions"][0]["post"]==t+20
    url=f"/api/compare?before={t}&after={t+20}"
    report=c.get(url).json()
    assert report["sessions"][0]["id"]==1
    assert report["drivers"]["Example"]==["1","2"]
    assert report["configuration"]["build"]==["1","2"]
    assert report["metrics"][0]["relative"] is None
    assert report["metrics"][1]["relative"]==10
    assert report["metrics"][1]["points"]==5
    assert report["metrics"][3]["delta"] is None
    assert any("Multiple" in w for w in report["warnings"])
    assert not report["comparable"] and report["evidence"][0]["label"]=="Inconclusive"
    assert "Example" in c.get(url+"&csv_report=true").text
    assert c.get(f"/api/compare?before={t}&after={t}").status_code==422
    save(folder,Sample(**row(t+91*DAY)))
    assert c.get(url).is_success


def test_unverified_and_zero_delta(folder):
    from backend import workflow
    from backend.store import connect
    from contextlib import closing
    with closing(connect(folder)) as db,db:
        workflow.refresh(db,workflow.Scan(items=[workflow.Offer(uid="one",title="Example")]))
        workflow.request_snapshot(db,uid="one")
    t=int(time.time())+1
    save(folder,Sample(**row(t)))
    with closing(connect(folder)) as db,db:
        with pytest.raises(ValueError):
            workflow.request_snapshot(db,session=1)
        workflow.request_snapshot(db,session=1,unverified=True)
    save(folder,Sample(**row(t+1),updates=[dict(title="Example",uid="other",time=t+1)]))
    report=api.compare_pair(t,t+1)
    assert "installed" not in report["sessions"][0]
    assert report["metrics"][0]["direction"]=="Unchanged"
    assert not report["evidence"]
