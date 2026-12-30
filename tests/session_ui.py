"""Run from project root. Only disposable synthetic rows are sent to port 8787."""
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

root = Path("private")/secrets.token_hex(12)
token = secrets.token_hex(32)
env = dict(os.environ,LENS_TOKEN=token,LENS_DATA=str(root))


def send(route="",body=None):
    req = Request("http://127.0.0.1:8787/api/agent"+route,
                  json.dumps(body).encode() if body is not None else None,
                  {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urlopen(req,timeout=4) as response:
        return json.load(response)


def start():
    global process
    process = subprocess.Popen([sys.executable,"-m","uvicorn","backend.api:app",
                                "--port","8787","--host","127.0.0.1","--no-access-log"],env=env)
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Fixture port unavailable")
        try:
            send()
            return
        except OSError:
            time.sleep(.1)
    raise TimeoutError


def sample(installed_at=None):
    installed = installed_at is not None
    t = int(time.time())
    send(body=dict(cpu=15 if installed else 10,ram=55,active=3,processes=120,time=t,
                   uptime=50 if installed else 7200,ac=True,model="Synthetic test",processor=None,
                   memory=8,build="2" if installed else "1",os="Fixture",indexing=False,
                   antivirus=False,updating=False,source="Mock",
                   updates=[dict(uid="mock",title="Synthetic test offer",time=installed_at)] if installed else []))


if __name__=="__main__":
    root.mkdir(parents=True)
    process=None
    try:
        start()
        send("/scan",dict(items=[dict(uid="mock",title="Synthetic test offer")]))
        ui = subprocess.Popen(["node","ui/smoke.mjs","8787","fixture"])
        for stage in range(2):
            for _ in range(200):
                if ui.poll() is not None:
                    raise RuntimeError("Dashboard test ended prematurely")
                if send()["capture"]:
                    break
                time.sleep(.2)
            else:
                raise TimeoutError
            if stage:
                while int(time.time())<=installed_at:
                    time.sleep(.1)
                sample(installed_at)
            else:
                sample()
            if stage==0:
                process.terminate()
                process.wait(10)
                time.sleep(1)
                start()
                installed_at=int(time.time())
                sample(installed_at)
        if ui.wait(30):
            raise RuntimeError("Dashboard test failed")
    finally:
        if process:
            process.terminate()
            process.wait(10)
        shutil.rmtree(root)
