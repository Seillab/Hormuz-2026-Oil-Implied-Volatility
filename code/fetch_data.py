"""Downloads the input files that cannot be redistributed (Cboe OVX and VIX via FRED) and refreshes the others.
Run once before run_b.py:  python code/fetch_data.py
Files land in data/. EIA prices are U.S. Government works; the GPR index is free for research use with citation."""
import os, urllib.request
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data'); os.makedirs(D, exist_ok=True)
SRC = {
    'fred_OVXCLS.csv': 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=OVXCLS',
    'fred_VIXCLS.csv': 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS',
}
for f, u in SRC.items():
    print('downloading', f); urllib.request.urlretrieve(u, os.path.join(D, f))
print('Done. Results are pinned to data up to 31 May 2026 (CUT in run_b.py); later FRED revisions to OVX/VIX are rare.')
