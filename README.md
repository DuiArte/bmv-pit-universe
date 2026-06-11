<sub>**DuiArte** · quantitative research · [methodology](https://github.com/DuiArte/ltcma-methodology) · [framework](https://github.com/DuiArte/signallib-framework) · [archive](https://github.com/DuiArte/backtests-archive) · [live site](https://duiarte.github.io/ltcma/)</sub>

# bmv-pit-universe

**A point-in-time equity universe for the Mexican Bolsa (BMV), with the delisted
names kept in.** 105 candidates probed, 86 recovered with usable history — **19 of
them delisted or suspended, with prices through death** — plus a monthly,
no-hindsight eligibility rule and the scripts to rebuild everything from free data.

![data](https://img.shields.io/badge/names-86%20(19%20dead)-blue)
![span](https://img.shields.io/badge/span-2008--2026-blue)
![license](https://img.shields.io/badge/code-MIT%20%C2%B7%20data-CC--BY--4.0-green)

---

## Why this exists

Free point-in-time constituent data for the Mexican market does not, to our
knowledge, exist. Every BMV backtest built from today's ticker list silently
conditions on survival — and on a ~40-name market that is not a refinement,
it is a large fraction of the measured result.

We learned this the expensive way. A 12-1 momentum strategy that looked like a
near-miss on a survivor universe (out-of-sample Sharpe **0.74**) decomposed, on
this panel, into:

| Universe | OOS-2022+ Sharpe |
|---|--:|
| Survivor list (today's board) | **0.74** |
| Point-in-time, survivor-like liquidity floor | 0.67 |
| Point-in-time, honest liquidity floor | **0.37** |

**Survivorship was roughly half the edge.** Roughly a third of the inflation is
the missing dead names; two thirds is the implicit only-the-megacaps-that-made-it
composition. The strategy was not promoted. The panel is the useful residue —
published so the next person doesn't have to rebuild it.

`scripts/survivorship_demo.py` reproduces the table above end-to-end.

## What's in here

```
data/universe_pit.csv            the registry: 86 names — ticker, bucket (live |
                                 delisted), sector, first/last panel date, note
                                 (what happened to the dead ones)
data/probe_results.csv           the full Yahoo probe (what resolved, what didn't)
data/universe_count_monthly.csv  eligible names per month under the primary rule
scripts/fetch_universe.py        rebuilds the daily Close/Volume panels from Yahoo
scripts/survivorship_demo.py     the PIT-vs-survivor decomposition, runnable
```

**No price data is redistributed** — Yahoo's terms don't allow it. The fetch
script rebuilds the panels in a few minutes; the registry and eligibility rule
are the durable assets.

## The eligibility rule (no hindsight)

A name is in the universe at month-end *t* iff, **using only data through *t***:

1. ≥ 13 months of price history (momentum lookback + skip),
2. traded on ≥ 50 of the last 63 sessions, and
3. median daily dollar volume over the last 63 sessions ≥ MXN 5M
   (10M = the survivor-like variant).

Rule 2 matters more than it looks: hard suspensions on the BMV freeze the last
print rather than delisting cleanly (ICA after 2017, AZTECA after 2023). The
traded-days test ejects frozen names as their volume dies — no delisting-date
hindsight needed.

Dead names that leave the panel mid-month exit at their last daily trade inside
that month (optimistic for hard suspensions; documented, not hidden).

## The dead names (the point of the dataset)

Recovered with history through death: **GEO, HOMEX, URBI** (the 2014–17
homebuilder bankruptcies), **ICA, CREAL, UNIFIN, GFAMSA, AEROMEX, AZTECA,
TELMEX, SAB**, and others — see the registry notes column.

## Known limitations — read before using

- **Residual survivorship remains.** Yahoo purges most *tender-offer* exits:
  ELEKTRA, IENOVA, LALA, GMODELO, OHLMEX/ALEATICA, COMERCI, BSMX, BACHOCO,
  GSANBOR, GMXT, JAVER and others are NOT recoverable from this source. Note the
  asymmetry: the purged names are mostly positive-outcome exits (acquired at a
  premium), while the bankruptcies are *in* the panel — so this panel is biased
  conservative for long strategies, which is the right direction to be wrong in,
  but it is still a bias. Treat results as bounds, not point estimates.
- ALFA only spans 2012-05 to 2022-08 on Yahoo (a data gap, not a delisting).
- Prices are Yahoo `.MX` adjusted closes; the dollar-volume floor uses adjusted
  close × share volume. Corporate-action quality is Yahoo's.
- The candidate list was hand-assembled (2018–26 delisting press coverage +
  known pre-2018 events + the current liquid board). It is not an official
  exchange registry; additions welcome.

## License

Code MIT. The registry CSVs are published under CC-BY-4.0 — cite as
*DuiArte, bmv-pit-universe (2026), github.com/DuiArte/bmv-pit-universe*.

---

<sub>Part of a research program that publishes its negative results — the full
record, including the finding this dataset produced (#15: survivorship is ~half
the measured edge in small markets), is at
<a href="https://duiarte.github.io/ltcma/research.html">duiarte.github.io/ltcma/research.html</a>.</sub>
