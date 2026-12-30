import subprocess, sys, time, webbrowser
from pathlib import Path
from threading import Thread

native = sys.argv[1]=="native"
url = "http://127.0.0.1:" + ("8765" if native else "8766")
if native:
    import uvicorn
    server = uvicorn.Server(uvicorn.Config("backend.api:app",host="127.0.0.1",port=8765,access_log=False))
    thread = Thread(target=server.run,daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            sys.exit("Backend failed to start")
        time.sleep(.1)
print(url,flush=True)
agent = subprocess.Popen([sys.executable,"-m","agent.client"])
try:
    if sys.argv[2]!="True":
        webbrowser.open(url)
    while not Path("private/stop").exists():
        if agent.poll() is not None or (native and not thread.is_alive()):
            sys.exit("Local service stopped unexpectedly")
        time.sleep(.5)
except KeyboardInterrupt:
    pass
finally:
    agent.terminate()
    agent.wait()
    if native:
        server.should_exit=True
        thread.join(10)
