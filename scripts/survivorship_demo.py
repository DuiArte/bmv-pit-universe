"""Survivorship decomposition demo — the reason this dataset exists.

Runs the SAME 12-1 momentum strategy (top quartile, long-only, excess of ^MXX,
15 bp per side) twice over 2010–2026:

  1. on the point-in-time universe (re-formed monthly, no hindsight,
     dead names eligible while alive-and-liquid), and
  2. on a fixed survivor list (26 names that are liquid TODAY — the list a
     backtest naively built from the current board would use).

On our run the out-of-sample (2022+) Sharpe decomposed as:
    survivor list  0.74  ->  PIT at survivor-like liquidity  0.67
                          ->  PIT at the honest 5M floor      0.37
i.e. survivorship was roughly half the measured edge. Your exact numbers will
drift with Yahoo's adjusted closes, but the gap is the point.

Run `fetch_universe.py` first (builds px_close_raw.parquet / px_volume_raw.parquet
from Yahoo — this repo does not redistribute price data).
"""
from __future__ import annotations
import pathlib
import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
DATA = HERE.parent / "data"

START_EVAL = "2010-01-01"
OOS_START = "2022-01-01"

# ---------- metrics (self-contained) ----------
def sharpe(r: pd.Series, ppy: int = 12) -> float:
    r = r.dropna()
    if len(r) < 12 or r.std(ddof=0) == 0:
        return float("nan")
    return float(r.mean() / r.std(ddof=0) * np.sqrt(ppy))

def max_drawdown(r: pd.Series) -> float:
    nav = (1 + r.dropna()).cumprod()
    return float((nav / nav.cummax() - 1).min())

# ---------- data (built by fetch_universe.py) ----------
px = pd.read_parquet(HERE / "px_close_raw.parquet")
vol = pd.read_parquet(HERE / "px_volume_raw.parquet")
px.index = pd.to_datetime(px.index).tz_localize(None)
vol.index = pd.to_datetime(vol.index).tz_localize(None)

probe = pd.read_csv(DATA / "probe_results.csv")
mxx = px.pop("^MXX")
vol = vol.reindex(columns=px.columns)

# monthly panels — NO forward-fill: dead names stay NaN after death
mpx = px.resample("ME").last()
mxx_m = mxx.resample("ME").last().pct_change()

dollar = px * vol
traded = (vol > 0) & px.notna()
med_dv_63 = dollar.where(traded).rolling(63, min_periods=20).median()
n_traded_63 = traded.rolling(63).sum()
med_dv_m = med_dv_63.resample("ME").last()
n_traded_m = n_traded_63.resample("ME").last()


def monthly_fwd_return(t_idx: int, names) -> pd.Series:
    """Month t -> t+1 return per name, death-aware: a name with no month-end
    print next month exits at its last daily trade inside the month (optimistic
    for hard suspensions — documented limitation)."""
    d0, d1 = mpx.index[t_idx], mpx.index[t_idx + 1]
    p0, p1 = mpx.loc[d0, names], mpx.loc[d1, names]
    out = p1 / p0 - 1.0
    for nm in out.index[p1.isna() & p0.notna()]:
        win = px.loc[d0:d1, nm].dropna()
        win = win[win.index > d0]
        out[nm] = (win.iloc[-1] / p0[nm] - 1.0) if len(win) else 0.0
    return out


def run(lookback=12, skip=1, frac=4, dv_floor=5e6, cost_side=15e-4, fixed_universe=None):
    """12-1 momentum, top 1/frac, equal weight, long-only excess vs ^MXX.
    fixed_universe=None -> point-in-time eligibility (the honest version);
    a ticker list -> the survivor-biased control."""
    rets = {}
    prev_w = pd.Series(dtype=float)
    mom = mpx.shift(skip) / mpx.shift(lookback) - 1.0
    for i in range(13, len(mpx.index) - 1):
        d = mpx.index[i]
        if d < pd.Timestamp(START_EVAL):
            continue
        nxt = mpx.index[i + 1]
        if fixed_universe is not None:
            elig = [c for c in fixed_universe
                    if not np.isnan(mom.loc[d].get(c, np.nan))
                    and not np.isnan(mpx.loc[d].get(c, np.nan))]
        else:
            row_dv, row_nt = med_dv_m.loc[d], n_traded_m.loc[d]
            elig = [c for c in mpx.columns
                    if (not np.isnan(mom.loc[d, c])) and (not np.isnan(mpx.loc[d, c]))
                    and row_nt.get(c, 0) >= 50 and row_dv.get(c, 0) >= dv_floor]
        if len(elig) < 16:
            continue
        s = mom.loc[d, elig].dropna()
        q = max(len(s) // frac, 3)
        top = s.nlargest(q).index
        w = pd.Series(1.0 / q, index=top)
        r_gross = float((w * monthly_fwd_return(i, list(top))).sum()) - float(mxx_m.loc[nxt])
        turn = float(w.subtract(prev_w, fill_value=0.0).abs().sum())
        rets[nxt] = r_gross - turn * cost_side
        prev_w = w
    return pd.Series(rets).sort_index()


# the survivor control: a fixed list of names liquid at the END of the sample —
# exactly what a universe naively built from today's board looks like
SURVIVORS_2026 = ["AMXB.MX", "WALMEX.MX", "GMEXICOB.MX", "FEMSAUBD.MX", "GFNORTEO.MX",
                  "CEMEXCPO.MX", "BIMBOA.MX", "ALSEA.MX", "GRUMAB.MX", "KIMBERA.MX",
                  "AC.MX", "PINFRA.MX", "GAPB.MX", "OMAB.MX", "ASURB.MX", "ORBIA.MX",
                  "GCARSOA1.MX", "TLEVISACPO.MX", "LABB.MX", "LIVEPOLC-1.MX",
                  "MEGACPO.MX", "BOLSAA.MX", "GENTERA.MX", "CHDRAUIB.MX", "Q.MX", "VESTA.MX"]

if __name__ == "__main__":
    print("running the same strategy three ways...\n")
    rows = []
    for label, kw in [
        ("survivor list (today's board)", dict(fixed_universe=SURVIVORS_2026)),
        ("PIT, survivor-like liquidity (10M floor)", dict(dv_floor=10e6)),
        ("PIT, honest 5M floor (primary)", dict()),
    ]:
        r = run(**kw)
        oos = r[r.index >= OOS_START]
        rows.append((label, len(r), sharpe(r), sharpe(oos), max_drawdown(r)))
        print(f"{label:42s} n={len(r):>3}  Sharpe full {sharpe(r):+.2f}  "
              f"OOS-2022+ {sharpe(oos):+.2f}  MaxDD {max_drawdown(r):+.1%}")
    print("\nThe OOS gap between the first and last row is survivorship — "
          "the dataset's reason to exist.")
