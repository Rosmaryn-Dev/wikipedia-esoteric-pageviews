"""Baselines for the Wikipedia esoteric-topics daily pageviews dataset (v2).
Task: forecast daily total views for 2026-09-01..2026-11-30 (91 days) from data up to 2026-08-31.
Models: seasonal naive (last week repeated), ETS (damped additive trend, weekly seasonality, log1p),
global LightGBM with features lagged by >= 91 days only (direct multi-horizon, no leakage)."""
import json, warnings
import numpy as np, pandas as pd
import lightgbm as lgb
from statsmodels.tsa.holtwinters import ExponentialSmoothing
warnings.filterwarnings("ignore")

H = 91
TEST_START, END = pd.Timestamp("2026-09-01"), pd.Timestamp("2026-11-30")
df = pd.read_csv("daily.csv.gz", usecols=["date", "wikidata", "group", "lang", "total"], parse_dates=["date"])
df["sid"] = df["wikidata"] + "_" + df["lang"]
P = df.pivot_table(index="date", columns="sid", values="total")
meta = df.drop_duplicates("sid").set_index("sid")[["group", "lang"]]

def smape(a, f):
    a, f = np.asarray(a, float), np.asarray(f, float); d = np.abs(a) + np.abs(f)
    return float(np.mean(np.where(d == 0, 0.0, 2 * np.abs(a - f) / np.where(d == 0, 1, d))) * 100)

def mase(a, f, train, m=7):
    t = np.asarray(train, float); s = np.mean(np.abs(t[m:] - t[:-m]))
    return float(np.mean(np.abs(np.asarray(a, float) - np.asarray(f, float))) / s) if s > 0 else float("nan")

# ---- local models
keep, fc = [], {}
for sid in P.columns:
    y = P[sid].dropna()
    tr, te = y[y.index < TEST_START], y[(y.index >= TEST_START) & (y.index <= END)]
    if len(tr) < 2 * 365 or len(te) < H:
        continue
    sn = np.tile(tr.values[-7:], H // 7 + 1)[:H]
    try:
        m = ExponentialSmoothing(np.log1p(tr.values[-3 * 365:]), trend="add", damped_trend=True,
                                 seasonal="add", seasonal_periods=7, initialization_method="estimated").fit()
        ets = np.clip(np.expm1(m.forecast(H)), 0, None)
    except Exception:
        ets = sn
    keep.append(sid); fc[sid] = {"seasonal_naive": sn, "ets": ets, "actual": te.values[:H], "train": tr.values}

# ---- global LightGBM (direct, lags >= 91)
L = np.log1p(P[keep])
feats = {}
for lag in [91, 92, 93, 94, 95, 96, 97, 98, 105, 112, 119, 182, 364]:
    feats[f"lag{lag}"] = L.shift(lag)
feats["mean28_91"] = L.shift(91).rolling(28, min_periods=14).mean()
feats["mean91_91"] = L.shift(91).rolling(91, min_periods=45).mean()
long = pd.concat({k: v.stack(future_stack=True) for k, v in feats.items()}, axis=1)
long["y"] = L.stack(future_stack=True)
long = long.reset_index().rename(columns={"level_1": "sid"})
long["dow"] = long["date"].dt.dayofweek; long["month"] = long["date"].dt.month; long["doy"] = long["date"].dt.dayofyear
long["lang"] = long["sid"].map(meta["lang"]).astype("category")
long["group"] = long["sid"].map(meta["group"]).astype("category")
long["sid_c"] = long["sid"].astype("category")
X_cols = [c for c in long.columns if c not in ("date", "sid", "y")]
trn = long[(long["date"] >= "2017-01-01") & (long["date"] < TEST_START)].dropna(subset=["y", "lag91"])
tst = long[(long["date"] >= TEST_START) & (long["date"] <= END)]
model = lgb.LGBMRegressor(n_estimators=600, learning_rate=0.05, num_leaves=63, min_child_samples=50,
                          subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
model.fit(trn[X_cols], trn["y"])
tst = tst.assign(pred=np.clip(np.expm1(model.predict(tst[X_cols])), 0, None))
for sid in keep:
    p = tst[tst["sid"] == sid].sort_values("date")["pred"].values[:H]
    fc[sid]["lightgbm"] = p

# ---- metrics
rows = []
for sid in keep:
    f = fc[sid]
    for mdl in ["seasonal_naive", "ets", "lightgbm"]:
        rows.append({"sid": sid, "group": meta.loc[sid, "group"], "lang": meta.loc[sid, "lang"], "model": mdl,
                     "smape": smape(f["actual"], f[mdl]), "mase": mase(f["actual"], f[mdl], f["train"])})
R = pd.DataFrame(rows)
R.to_csv("baseline_per_series.csv", index=False)
agg = R.groupby("model").agg(series=("sid", "nunique"), smape_mean=("smape", "mean"), smape_median=("smape", "median"),
                             mase_mean=("mase", "mean"), mase_median=("mase", "median")).round(3)
by_group = R.groupby(["model", "group"])[["smape", "mase"]].median().round(3)
print(agg.to_string()); print(); print(by_group.to_string())
json.dump({"task": "91-day daily forecast, train <= 2026-08-31, test 2026-09-01..2026-11-30",
           "series_evaluated": len(keep), "overall": agg.reset_index().to_dict("records"),
           "median_by_group": by_group.reset_index().to_dict("records")}, open("baselines.json", "w"), indent=1)
