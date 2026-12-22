"""Doc 396 - the whole commodity list, daily, free (Yahoo continuous front futures). DK 20 Dec 11:50 (Barbados): "we hardly worked on these, and never
looked at any of the many many others" / "Lumber OJ alsorts". Data only, runs in GitHub Actions. Output data_commod/<name>.csv (Open High Low Close Volume)."""
import os, time, pandas as pd, yfinance as yf
OUT = "data_commod"; os.makedirs(OUT, exist_ok=True)
SY = {"WTI": "CL=F", "BRENT": "BZ=F", "NATGAS": "NG=F", "HEATOIL": "HO=F", "GASOLINE": "RB=F",
      "GOLD": "GC=F", "SILVER": "SI=F", "COPPER": "HG=F", "PLATINUM": "PL=F", "PALLADIUM": "PA=F", "ALUMINIUM": "ALI=F",
      "CORN": "ZC=F", "WHEAT": "ZW=F", "KCWHEAT": "KE=F", "SOYBEANS": "ZS=F", "SOYMEAL": "ZM=F", "SOYOIL": "ZL=F", "OATS": "ZO=F", "ROUGHRICE": "ZR=F",
      "COFFEE": "KC=F", "COCOA": "CC=F", "SUGAR": "SB=F", "COTTON": "CT=F", "ORANGEJUICE": "OJ=F", "LUMBER_OLD": "LBS=F", "LUMBER": "LBR=F",
      "LIVECATTLE": "LE=F", "LEANHOGS": "HE=F", "FEEDERCATTLE": "GF=F", "MILK": "DC=F",
      # exchange-traded proxies (no futures roll in the price): useful as a cross-check and for the share account
      "ETF_USO": "USO", "ETF_UNG": "UNG", "ETF_DBA": "DBA", "ETF_DBC": "DBC", "ETF_CORN": "CORN", "ETF_WEAT": "WEAT", "ETF_SOYB": "SOYB", "ETF_CPER": "CPER", "ETF_PPLT": "PPLT", "ETF_PALL": "PALL", "ETF_GLD": "GLD", "ETF_SLV": "SLV", "ETF_BNO": "BNO", "ETF_UGA": "UGA", "ETF_DBB": "DBB", "ETF_DBE": "DBE", "ETF_DBO": "DBO", "ETF_CANE": "CANE", "ETF_WOOD": "WOOD"}
for nm, t in SY.items():
    for a in range(3):
        try:
            d = yf.download(t, start="1990-01-01", auto_adjust=False, progress=False)
            if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
            if len(d): d.to_csv(f"{OUT}/{nm}.csv"); print(nm, t, len(d), d.index[0].date(), d.index[-1].date(), flush=True); break
            print(nm, t, "empty", flush=True)
        except Exception as e: print(nm, t, "failed", e, flush=True)
        time.sleep(5 * (a + 1))
