import json, os, sys, time
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler
from .probe import capture
from threading import Thread
from .available import scan


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


client = build_opener(ProxyHandler({}),LocalOnly())


def send(body=None, suffix=""):
    req = Request("http://127.0.0.1:8765/api/agent"+suffix,
                  json.dumps(body).encode() if body else None,
                  {"Authorization":"Bearer "+os.environ["LENS_TOKEN"],"Content-Type":"application/json"})
    with client.open(req,timeout=10) as res:
        return json.load(res)


def search():
    try:
        send(scan(),"/scan")
    except (OSError,ValueError):
        try:
            send({"error":"Scan submission failed. Retry the search."},"/scan")
        except OSError:
            pass


def main():
    interval = max(30, int(os.environ.get("LENS_INTERVAL_SECONDS", "900")))
    due = 0
    worker = None
    while True:
        try:
            job = send()
            if job.get("scan") and "--once" not in sys.argv and (not worker or not worker.is_alive()):
                worker = Thread(target=search,daemon=True)
                worker.start()
            if time.monotonic()>=due or job["capture"]:
                send(capture())
                due = time.monotonic()+interval
                if "--once" in sys.argv:
                    return
        except (OSError,ValueError) as error:
            if "--once" in sys.argv:
                raise
            print(type(error).__name__,flush=True)
            time.sleep(8)
        time.sleep(2)


if __name__=="__main__":
    main()
