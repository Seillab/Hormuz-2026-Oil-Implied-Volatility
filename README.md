# Replication package: "When oil rallies get riskier: implied volatility during the 2026 Strait of Hormuz closure"

## Data
Included in data/:
- RBRTEd.xls, RWTCd.xls: EIA daily Brent and WTI Cushing spot prices (U.S. Government works).
- gpr_daily.xls: Caldara–Iacoviello daily geopolitical risk index (matteoiacoviello.com/gpr.htm). Cite Caldara & Iacoviello (2022, AER).
- fred_DCOILBRENTEU.csv, fred_DCOILWTICO.csv: FRED copies of the EIA prices, used as a cross-check.

Not included, because the Cboe indices are copyrighted:
- OVX and VIX. Run `python code/fetch_data.py` to download fred_OVXCLS.csv and fred_VIXCLS.csv from FRED. Check every input with `sha256sum -c data/SHA256SUMS.txt` (run from this folder).

data/SHA256SUMS.txt holds checksums for every file as used on 12 Dec 2026, including the two downloaded files, so you can confirm you have identical inputs.

## Run
    pip install pandas numpy statsmodels matplotlib xlrd openpyxl
    python code/fetch_data.py   # downloads OVX and VIX
    python code/run_b.py        # writes every table, figure and number to outputs/

## Outputs map
- Table 1: tableB1_windows.csv
- Table 2: tableB2_episodes.csv (the placebo distribution is in placebo_windows.csv)
- Table 3: resultsB.json → "regressions"
- Table 4: tableB4_robustness.csv
- Figs. 1–2: figB1_uncertainty.png, figB2_placebo.png
- Every number quoted in the text: resultsB.json

## Definitions
- Windows: baseline 2–27 Feb 2026; acute 2 Mar–15 Apr 2026; follow-up 16 Apr–29 May 2026, on common trading days. Data are cut at 31 May 2026.
- Realised volatility is the 20-day SD of daily log returns × sqrt(252) × 100.
- RCA = (U_acute/U_base − 1)/(P_acute/P_base − 1).
- Regressions use Newey–West HAC standard errors with 5 lags, over the sample Jan 2008–May 2026.

## Companion paper
The Brent–WTI companion paper (Journal of Commodity Markets) has its own repository: https://github.com/Seillab/Hormuz-2026-Brent-WTI. The two papers share windows and price data but report no common results.
