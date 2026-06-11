"""v2.2 step 1 — probe Yahoo for ALL candidate BMV names (current + delisted).

Point-in-time fix for the v2.1 survivorship caveat: the universe must contain
names that later DIED (M&A tender, bankruptcy, going-private). Candidate list
hand-built from: elceo.com delisting article (2018-2026, fetched 2026-06-10),
known pre-2018 events (GMODELO/ABI 2013, TELMEX 2012, COMERCI->LACOMER 2016,
GEO/HOMEX/URBI homebuilder bankruptcies 2014-2017), and the v2.1 live list.

Output: probe_results.csv (ticker, status, rows, first, last) + px_raw.parquet
(daily Close + Volume panels for everything that resolves).
"""
from __future__ import annotations
import json, pathlib, time
import pandas as pd
import yfinance as yf

HERE = pathlib.Path(__file__).parent

# (ticker, bucket, sector, note)  bucket: live | delisted | renamed_history
CANDS = [
    # --- v2.1 live list (27) ---
    ("AMXB.MX", "live", "telecom", "America Movil (AMXL->AMXB 2023, Yahoo carries history)"),
    ("WALMEX.MX", "live", "staples", "Walmart de Mexico"),
    ("GMEXICOB.MX", "live", "materials", "Grupo Mexico"),
    ("FEMSAUBD.MX", "live", "staples", "FEMSA"),
    ("GFNORTEO.MX", "live", "financials", "Banorte"),
    ("CEMEXCPO.MX", "live", "materials", "Cemex"),
    ("BIMBOA.MX", "live", "staples", "Bimbo"),
    ("ALSEA.MX", "live", "discretionary", "Alsea"),
    ("GRUMAB.MX", "live", "staples", "Gruma"),
    ("KIMBERA.MX", "live", "staples", "Kimberly-Clark Mex"),
    ("AC.MX", "live", "staples", "Arca Continental"),
    ("KOFUBL.MX", "live", "staples", "Coca-Cola FEMSA (KOFL->KOFUBL 2019)"),
    ("PINFRA.MX", "live", "industrials", "Pinfra"),
    ("GAPB.MX", "live", "industrials", "GAP airports"),
    ("OMAB.MX", "live", "industrials", "OMA airports"),
    ("ASURB.MX", "live", "industrials", "ASUR airports"),
    ("ORBIA.MX", "live", "materials", "Orbia (ex Mexichem, history carried)"),
    ("GCARSOA1.MX", "live", "industrials", "Grupo Carso"),
    ("TLEVISACPO.MX", "live", "telecom", "Televisa"),
    ("LABB.MX", "live", "healthcare", "Genomma Lab"),
    ("LIVEPOLC-1.MX", "live", "discretionary", "Liverpool"),
    ("MEGACPO.MX", "live", "telecom", "Megacable"),
    ("BOLSAA.MX", "live", "financials", "Bolsa Mexicana"),
    ("GENTERA.MX", "live", "financials", "Gentera (ex Compartamos)"),
    ("CHDRAUIB.MX", "live", "staples", "Chedraui"),
    ("Q.MX", "live", "financials", "Qualitas"),
    ("VESTA.MX", "live", "industrials", "Vesta (IPO 2012)"),
    # --- additional live names for breadth (PIT-liquid at various points) ---
    ("ALFAA.MX", "live", "industrials", "Alfa"),
    ("PE&OLES.MX", "live", "materials", "Penoles"),
    ("GFINBURO.MX", "live", "financials", "Inbursa"),
    ("ALPEKA.MX", "live", "materials", "Alpek (IPO 2012)"),
    ("VOLARA.MX", "live", "industrials", "Volaris (IPO 2013)"),
    ("CUERVO.MX", "live", "staples", "Becle/Cuervo (IPO 2017)"),
    ("BBAJIOO.MX", "live", "financials", "BanBajio (IPO 2017)"),
    ("RA.MX", "live", "financials", "Regional (Banregio)"),
    ("GCC.MX", "live", "materials", "GCC cement"),
    ("TRAXIONA.MX", "live", "industrials", "Traxion (IPO 2017)"),
    ("LACOMERUBC.MX", "live", "staples", "La Comer (ex-Comerci spin 2016)"),
    ("SORIANAB.MX", "live", "staples", "Soriana"),
    ("HERDEZ.MX", "live", "staples", "Herdez"),
    ("ARA.MX", "live", "discretionary", "Consorcio ARA homebuilder"),
    ("AGUA.MX", "live", "industrials", "Rotoplas (IPO 2014)"),
    ("VITROA.MX", "live", "materials", "Vitro"),
    ("SIMECB.MX", "live", "materials", "Simec steel"),
    ("ICHB.MX", "live", "materials", "ICH steel"),
    ("AXTELCPO.MX", "live", "telecom", "Axtel"),
    ("DANHOS13.MX", "skip", "reit", "FIBRA - excluded by design"),
    ("GISSAA.MX", "live", "industrials", "Grupo Industrial Saltillo"),
    ("KUOB.MX", "live", "industrials", "Grupo KUO"),
    ("CMOCTEZ.MX", "live", "materials", "Cementos Moctezuma (illiquid)"),
    ("FRAGUAB.MX", "live", "staples", "Fragua pharmacies (illiquid)"),
    ("GPH1.MX", "live", "discretionary", "Grupo Palacio Hierro (illiquid)"),
    ("MINSAB.MX", "live", "staples", "Minsa (illiquid)"),
    ("AUTLANB.MX", "live", "materials", "Autlan"),
    ("POCHTECB.MX", "live", "materials", "Pochteca"),
    ("CYDSASAA.MX", "live", "materials", "Cydsa"),
    ("HCITY.MX", "live", "discretionary", "Hoteles City Express"),
    ("VINTE.MX", "live", "discretionary", "Vinte homebuilder (IPO 2016)"),
    ("CADUA.MX", "live", "discretionary", "Cadu homebuilder (IPO 2015)"),
    ("HOTEL.MX", "live", "discretionary", "Grupo Hotelero Santa Fe"),
    ("SPORTS.MX", "live", "discretionary", "Sports World"),
    ("BAFARB.MX", "live", "staples", "Bafar"),
    ("GMD.MX", "live", "industrials", "GMD infra (illiquid)"),
    ("PASAB.MX", "live", "industrials", "PASA (illiquid)"),
    # --- delisted / suspended (the point of v2.2) ---
    ("ELEKTRA.MX", "delisted", "discretionary", "Grupo Elektra - delisted 2025-04 (tax/restructuring)"),
    ("AZTECACPO.MX", "delisted", "telecom", "TV Azteca - suspended 2023, delisted 2026"),
    ("LALAB.MX", "delisted", "staples", "Grupo Lala - tender 2021/22"),
    ("IENOVA.MX", "delisted", "energy", "IEnova - Sempra OPA 2021"),
    ("BSMXB.MX", "delisted", "financials", "Santander Mexico - tender 2023"),
    ("SANMEXB.MX", "delisted", "financials", "Santander Mexico old ticker"),
    ("BACHOCOB.MX", "delisted", "staples", "Bachoco - tender, delisted 2024"),
    ("GSANBORB-1.MX", "delisted", "discretionary", "Grupo Sanborns - tender 2024"),
    ("AEROMEX.MX", "delisted", "industrials", "Aeromexico - Ch11, delisted 2022"),
    ("ALEATIC.MX", "delisted", "industrials", "Aleatica (ex OHLMEX) - delisted 2025"),
    ("OHLMEX.MX", "delisted", "industrials", "OHL Mexico pre-rename"),
    ("ICA.MX", "delisted", "industrials", "Empresas ICA - bankrupt 2017, suspended"),
    ("GEOB.MX", "delisted", "discretionary", "Corporacion GEO - bankrupt, delisted 2020"),
    ("HOMEX.MX", "delisted", "discretionary", "Homex - bankrupt 2014+"),
    ("URBI.MX", "delisted", "discretionary", "Urbi - bankrupt, delisted 2024"),
    ("JAVER.MX", "delisted", "discretionary", "Javer - acquired by Vinte 2025"),
    ("GMXT.MX", "delisted", "industrials", "GMexico Transportes - delisted 2025"),
    ("NEMAKA.MX", "delisted", "industrials", "Nemak - delisted 2021 per elceo"),
    ("RASSINICPO.MX", "delisted", "industrials", "Rassini - tender 2019"),
    ("SANLUISCPO.MX", "delisted", "industrials", "SanLuis Corp - 2019"),
    ("GFINTERO.MX", "delisted", "financials", "Interacciones - merged Banorte 2018"),
    ("MAXCOMA.MX", "delisted", "telecom", "Maxcom - delisted 2022"),
    ("SITES1A-1.MX", "delisted", "telecom", "Telesites - tender 2023"),
    ("SITESB-1.MX", "delisted", "telecom", "Telesites alt ticker"),
    ("ELEMENT.MX", "delisted", "materials", "Elementia - delisted 2023"),
    ("PAPPEL.MX", "delisted", "materials", "Bio Pappel - tender 2021"),
    ("GENSEG.MX", "delisted", "financials", "General de Seguros 2021"),
    ("MFRISCOA-1.MX", "delisted", "materials", "Minera Frisco - tender"),
    ("IDEALB-1.MX", "delisted", "industrials", "IDEAL - tender 2021"),
    ("CREAL.MX", "delisted", "financials", "Credito Real - bankrupt 2022"),
    ("UNIFINA.MX", "delisted", "financials", "Unifin - bankrupt 2022"),
    ("GFAMSAA.MX", "delisted", "discretionary", "Famsa - insolvent 2020"),
    ("GMODELOC.MX", "delisted", "staples", "Grupo Modelo - ABI tender 2013"),
    ("TELMEXL.MX", "delisted", "telecom", "Telmex - Slim tender 2012"),
    ("COMERCIUBC.MX", "delisted", "staples", "Comerci - restructured to LaComer 2016"),
    ("SAB.MX", "delisted", "healthcare", "Grupo Casa Saba - 2018"),
    ("CERAMICB.MX", "delisted", "materials", "Interceramic - 2024"),
    ("POSADASA.MX", "delisted", "discretionary", "Grupo Posadas (delisted?)"),
    ("CULTIBAB.MX", "live", "staples", "Cultiba (illiquid)"),
    ("FINDEP.MX", "live", "financials", "Financiera Independencia"),
    ("DINEB.MX", "live", "industrials", "Dine (illiquid)"),
    ("CIEB.MX", "live", "discretionary", "CIE entertainment"),
]

rows = []
panels_c, panels_v = {}, {}
for tkr, bucket, sector, note in CANDS:
    if bucket == "skip":
        continue
    try:
        df = yf.download(tkr, start="2008-01-01", end="2026-06-10",
                         auto_adjust=True, progress=False)
        if df is None or len(df) == 0:
            rows.append((tkr, bucket, sector, "NO_DATA", 0, "", "", note))
            print(f"{tkr:16s} NO_DATA")
        else:
            c = df["Close"]
            v = df["Volume"]
            if isinstance(c, pd.DataFrame):
                c = c.iloc[:, 0]
            if isinstance(v, pd.DataFrame):
                v = v.iloc[:, 0]
            c = c.dropna()
            rows.append((tkr, bucket, sector, "OK", len(c),
                         str(c.index.min().date()), str(c.index.max().date()), note))
            panels_c[tkr] = c
            panels_v[tkr] = v
            print(f"{tkr:16s} OK    {len(c):>5} rows  {c.index.min().date()} .. {c.index.max().date()}")
        time.sleep(0.3)
    except Exception as e:
        rows.append((tkr, bucket, sector, f"ERR:{type(e).__name__}", 0, "", "", note))
        print(f"{tkr:16s} ERR   {e}")

# index
mxx = yf.download("^MXX", start="2008-01-01", end="2026-06-10", auto_adjust=True, progress=False)["Close"]
if isinstance(mxx, pd.DataFrame):
    mxx = mxx.iloc[:, 0]
panels_c["^MXX"] = mxx.dropna()

out = pd.DataFrame(rows, columns=["ticker", "bucket", "sector", "status", "rows", "first", "last", "note"])
out.to_csv(HERE / "probe_results.csv", index=False)
pd.DataFrame(panels_c).to_parquet(HERE / "px_close_raw.parquet")
pd.DataFrame(panels_v).to_parquet(HERE / "px_volume_raw.parquet")
ok = out[out.status == "OK"]
print(f"\nresolved {len(ok)}/{len(out)} tickers ({(ok.bucket=='delisted').sum()} delisted recovered)")
