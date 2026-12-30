import json, platform, re, subprocess, time, winreg
from pathlib import Path
import psutil


def registry(path, key):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as h:
            return winreg.QueryValueEx(h, key)[0]
    except OSError:
        return None


def run(*args):
    return subprocess.check_output(args, timeout=45, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW)


def capture():
    try:
        data = json.loads(run("powershell.exe", "-NoProfile", "-NonInteractive",
                              "-Command", Path(__file__).with_name("windows.ps1").read_text()))
    except (OSError, ValueError, subprocess.SubprocessError):
        data = {}
    try:
        plan = run("powercfg.exe", "/getactivescheme").decode(errors="replace")
        data["plan"] = re.search(r"\((.+)\)", plan)[1]
    except (OSError, TypeError, subprocess.SubprocessError):
        pass
    processes = list(psutil.process_iter(["name"], ad_value=None))
    for p in processes:
        try:
            p.cpu_percent()
        except psutil.Error:
            pass
    cpu = psutil.cpu_percent(1)
    active = set()
    for p in processes:
        try:
            if p.cpu_percent() >= 2:
                active.add((p.info["name"] or "").lower())
        except psutil.Error:
            pass
    battery = psutil.sensors_battery()
    cv = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    revision = registry(cv, "UBR")
    build = platform.version() + (f".{revision}" if revision is not None else "")
    return dict(data, time=int(time.time()), cpu=cpu, ram=psutil.virtual_memory().percent,
                memory=round(psutil.virtual_memory().total/2**30, 1),
                processor=registry(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"),
                model=registry(r"HARDWARE\DESCRIPTION\System\BIOS", "SystemFamily"),
                os="Windows " + platform.win32_ver()[0] + " " + str(registry(cv,"DisplayVersion") or ""),
                build=build, uptime=max(0,int(time.time()-psutil.boot_time())),
                battery=battery.percent if battery else None, ac=battery.power_plugged if battery else None,
                processes=len(processes), active=len(active),
                indexing=bool(active & {"searchindexer.exe","searchprotocolhost.exe"}),
                antivirus=bool(active & {"msmpeng.exe","mpsigstub.exe"}),
                updating=bool(active & {"tiworker.exe","trustedinstaller.exe","mousocoreworker.exe"})
                         or Path(r"C:\Windows\WinSxS\pending.xml").exists())


if __name__ == "__main__":
    print({k:v for k,v in capture().items() if k not in ("drivers","updates")})
