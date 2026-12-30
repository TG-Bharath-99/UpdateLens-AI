"""No network or Windows Update operations in this suite."""
import json
import subprocess
from agent import available


def test_support_excerpt_identity():
    html = """<title>Windows KB1000000</title><h2>Known issues</h2>
    <p>Example synthetic issue for the test fixture.</p>
    <h2>Prerequisites</h2><p>Example synthetic prerequisite.</p>"""
    assert not available.excerpts(html,"KB2000000")
    assert set(available.excerpts(html,"KB1000000"))=={"Known issues","Prerequisites"}


def test_scan_no_offers_and_failure(monkeypatch):
    monkeypatch.setattr(subprocess,"CREATE_NO_WINDOW",0,raising=False)
    monkeypatch.setattr(subprocess,"check_output",lambda *a,**k:json.dumps({"items":[]}))
    assert available.scan()=={"items":[]}
    def denied(*args,**kwargs):
        raise PermissionError
    monkeypatch.setattr(subprocess,"check_output",denied)
    assert "error" in available.scan()
