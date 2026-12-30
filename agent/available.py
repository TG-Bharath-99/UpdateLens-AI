"""WUA search and optional Microsoft Support excerpts. No downloader or installer."""
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, build_opener
from concurrent.futures import ThreadPoolExecutor


class MicrosoftOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlparse(newurl)
        if u.scheme == "https" and u.netloc == "support.microsoft.com":
            return super().redirect_request(req, fp, code, msg, headers, newurl)


class Notes(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.tag = None

    def handle_starttag(self, tag, attrs):
        if tag in ("title","h1","h2","h3","h4","p","li","td"):
            self.tag, self.text = tag, []

    def handle_data(self, data):
        if self.tag:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == self.tag:
            value = " ".join("".join(self.text).split())
            if value:
                self.blocks.append((tag,value))
            self.tag = None


def excerpts(html, kb):
    parser = Notes()
    parser.feed(html)
    if not any(tag in ("title","h1") and re.search(r"\b"+kb+r"\b",v,re.I)
               for tag,v in parser.blocks):
        return {}
    notes = {}
    section = ""
    for tag,text in parser.blocks:
        if tag.startswith("h") or (len(text)<70 and text.lower() in
                ("prerequisites","known issues","before installing this update")):
            section = text
            continue
        if tag=="title" or not section or len(text)<15:
            continue
        for key,pattern in [
            ("Known issues",r"known issues|symptom"),
            ("Prerequisites",r"prerequisite|before install|requires? .*install"),
            ("Compatibility",r"incompatible|compatibility|safeguard hold"),
            ("Security",r"security|vulnerabilit"),
            ("Fixes",r"\bfix(es|ed)?\b|resolves|addresses"),
            ("Benefits and changes",r"improvement|highlight|enhancement|new feature|summary"),
        ]:
            if re.search(pattern,section+" "+text,re.I):
                notes.setdefault(key,text[:450]+("..." if len(text)>450 else ""))
                break
    return notes


def enrich(item):
    if not item.get("kb"):
        return
    kb = item["kb"][0]
    if not re.fullmatch(r"KB\d{4,10}",kb):
        return
    try:
        with build_opener(MicrosoftOnly()).open("https://support.microsoft.com/help/"+kb[2:],timeout=6) as response:
            item["notes"] = excerpts(response.read(2500000).decode("utf8","replace"),kb)
    except (ValueError,OSError):
        pass


def scan():
    try:
        output = subprocess.check_output(
            ["powershell.exe","-NoProfile","-NonInteractive","-Command",
             Path(__file__).with_name("scan.ps1").read_text()],
            stderr=subprocess.PIPE, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
        items = json.loads(output)["items"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(enrich,items))
        return {"items":items}
    except (ValueError,OSError,KeyError,subprocess.SubprocessError):
        return {"error":"Windows Update search incomplete. Check Windows Update access and connectivity, then retry."}
