from collections import Counter
from .stats import clean, distinct, DAY

FEATURES = ["cpu","ram","active","processes","uptime"]
VERSION = 1


def analyze(rows, events, root, train=False):
    latest = rows[-1] if rows else {}
    device = [latest.get(k) for k in ("model","processor","memory")]
    dates = {e["time"]//DAY for e in events}
    eligible = distinct([r for r in rows[:-1] if clean(r)
                         and [r[k] for k in ("model","processor","memory")] == device
                         and not dates.intersection({r["time"]//DAY,r["time"]//DAY-1})])
    sessions = Counter(round((r["time"]-r["uptime"])/300) for r in eligible)
    loads = Counter(r["active"]//5 for r in eligible)
    days = len({r["time"]//DAY for r in eligible})
    count = len(eligible)
    enough = (count>=500 and days>=7 and sum(n>=30 for n in sessions.values())>=3
              and sum(n>=40 for n in loads.values())>=2
              and all(len({r[k] for r in eligible})>=5 for k in FEATURES[:2]))
    info = dict(count=count, days=days, sessions=len(sessions), ready=enough, status="Collecting baseline")
    path = root/"forest.joblib"
    if not path.exists() and not (train and enough):
        if enough:
            info["status"]="Ready for review"
        return info
    try:
        import joblib
        import numpy as np
        import pandas as pd
        from sklearn.ensemble import IsolationForest
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import RobustScaler
        if train and enough:
            x = pd.DataFrame(eligible)[FEATURES].astype(float)
            cut = int(count*.8)
            fit, hold = x.iloc[:cut], x.iloc[cut:]
            if not np.isfinite(x).all().all() or fit.nunique().min()<2:
                return dict(info,ready=False,status="Training window lacks variation")
            pipe = make_pipeline(RobustScaler(), IsolationForest(n_estimators=150,random_state=42))
            pipe.fit(fit)
            artifact = dict(version=VERSION,device=device,pipe=pipe,center=fit.median(),
                            through=eligible[-1]["time"], held=len(hold),
                            flagged=int((pipe.predict(hold)==-1).sum()))
            tmp = path.with_suffix(".tmp")
            joblib.dump(artifact,tmp)
            tmp.replace(path)
        model = joblib.load(path)
        if model["version"]!=VERSION or device!=model["device"]:
            return dict(info,status="Model mismatch")
        info.update({k:model[k] for k in ("version","through","held","flagged")})
        if not clean(latest) or latest["time"]<=model["through"]:
            return dict(info,status="Waiting for clean observation")
        current = pd.DataFrame([latest])[FEATURES].astype(float)
        score = float(model["pipe"].decision_function(current)[0])
        return dict(info,status="Anomaly" if score<0 else "Within model bounds",
                    score=round(score,5), deviations=(current.iloc[0]-model["center"]).round(2).to_dict())
    except (ImportError,OSError,ValueError,EOFError,KeyError,AttributeError):
        return dict(info,status="Model unavailable · check dependencies or retrain")
