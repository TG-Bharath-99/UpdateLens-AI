from statistics import median

DAY = 86400


def clean(r):
    return r["uptime"] >= 1800 and not any(r[k] for k in ("indexing","antivirus","updating"))


def context(r):
    return (r["ac"], r.get("plan"), r["uptime"] < 7200, r["active"]//5, r["processes"]//50)


def distinct(rows):
    result = []
    for r in rows:
        if not result or r["time"]-result[-1]["time"] >= 300:
            result.append(r)
    return result


def metric(before, after):
    center = median(before)
    delta = median(after)-center
    mad = median(abs(v-center) for v in before)
    return dict(before=center, after=median(after), mad=mad,
                percent=round(100*delta/center,2) if center else None,
                limit=max(5,3*mad), delta=round(delta,2))


def compare(rows, at):
    groups = {}
    for r in rows:
        if clean(r) and 0 < abs(r["time"]-at) <= 14*DAY:
            groups.setdefault(context(r), [[],[]])[int(r["time"]>at)].append(r)
    pairs = [(distinct(a), distinct(b)) for a,b in groups.values()]
    a,b = max(pairs, key=lambda p:min(map(len,p)), default=([],[]))
    result = dict(label="Inconclusive", before=len(a), after=len(b), metrics={},
                  reason="Need five matching samples on each side within 14 days.")
    if min(len(a),len(b)) < 5:
        return result
    keys = ("cpu","ram")
    metrics = {k:metric([r[k] for r in a],[r[k] for r in b]) for k in keys}
    result.update(metrics=metrics, context=context(a[0]),
                  samples=[[r["time"] for r in group] for group in (a,b)])
    def direction(r):
        moves = [(r[k]-metrics[k]["before"])/metrics[k]["limit"] for k in keys]
        return 2 if max(moves)>=1 and min(moves)<=-1 else 1 if max(moves)>=1 else -1 if min(moves)<=-1 else 0
    signs = list(map(direction,b))
    last = signs[-3:]
    span = b[-1]["time"]-b[0]["time"]
    if last == [0]*3 and signs[:-3].count(1)>=2:
        label, reason = "Temporary Degradation","Repeated high usage followed by three recovered samples."
    elif last == [1]*3 and signs.count(1)>len(b)/2 and b[-1]["time"]-b[signs.index(1)]["time"]>=DAY:
        label, reason = "Persistent Degradation","Elevated usage repeated across at least 24 hours."
    elif last == [-1]*3 and signs.count(-1)>len(b)/2:
        label, reason = "Improved","Most matched samples show lower resource use."
    elif signs.count(0)>=0.8*len(b) and last == [0]*3:
        label, reason = "Stable","Most readings stayed inside the baseline bounds."
    else:
        label, reason = "Inconclusive","Mixed changes or insufficient follow-up."
    return dict(result,label=label,reason=reason,spanHours=round(span/3600,1))

