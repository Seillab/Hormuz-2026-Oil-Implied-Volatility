"""Implied vs realised oil-volatility amplification during the 2026 Strait of Hormuz closure.
Reproduces all numbers, tables and figures. Run: python3 -I code/run_b.py
"""
import os, json, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
warnings.filterwarnings('ignore')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, O = os.path.join(ROOT, 'data'), os.path.join(ROOT, 'outputs'); os.makedirs(O, exist_ok=True)
CUT = '2026-05-31'

def eia(f):
    x = pd.read_excel(os.path.join(D, f), sheet_name='Data 1', skiprows=2); x.columns = ['date', 'v']
    x['date'] = pd.to_datetime(x['date']); return x.dropna().set_index('date')['v'].astype(float)
def fred(s):
    x = pd.read_csv(os.path.join(D, f'fred_{s}.csv'), parse_dates=['observation_date']); x.columns = ['date', 'v']
    x['v'] = pd.to_numeric(x['v'], errors='coerce'); return x.dropna().set_index('date')['v']
g = pd.read_excel(os.path.join(D, 'gpr_daily.xls'))
gpr = g.set_index(pd.to_datetime(g['date']))['GPRD'].astype(float)

X = pd.concat({'brent': eia('RBRTEd.xls'), 'wti': eia('RWTCd.xls'), 'ovx': fred('OVXCLS'), 'vix': fred('VIXCLS')}, axis=1, sort=True)
X = X.dropna().loc['2007-05-10':CUT]
X['gpr'] = gpr.reindex(X.index)
r = 100 * np.log(X[['brent', 'wti']]).diff()
X['rv_brent'] = r.brent.rolling(20).std() * np.sqrt(252)   # annualised %, comparable with OVX
X['rv_wti'] = r.wti.rolling(20).std() * np.sqrt(252)
X['r_wti'] = r.wti; X['r_brent'] = r.brent
X.to_csv(os.path.join(O, 'panel_daily.csv'), float_format='%.4f')
R = {}

WIN = {'Baseline': ('2026-02-01', '2026-02-27'), 'Acute': ('2026-02-28', '2026-04-15'), 'Follow-up': ('2026-04-16', CUT)}
cols = {'brent': 'Brent (USD/bbl)', 'wti': 'WTI (USD/bbl)', 'ovx': 'OVX (%)', 'rv_wti': 'Realised vol, WTI (%, ann.)',
        'rv_brent': 'Realised vol, Brent (%, ann.)', 'vix': 'VIX (%)', 'gpr': 'GPR index'}
rows = []
for k, (a, z) in WIN.items():
    seg = X.loc[a:z]
    for c, lab in cols.items():
        s = seg[c].dropna(); rows.append(dict(window=k, series=lab, n=len(s), mean=s.mean(), sd=s.std(), min=s.min(), max=s.max()))
T1 = pd.DataFrame(rows); T1.to_csv(os.path.join(O, 'tableB1_windows.csv'), index=False, float_format='%.2f')
R['windows'] = T1.to_dict('records')

def amp(seg0, seg1, u, p):
    U = seg1[u].mean() / seg0[u].mean(); PR = seg1[p].mean() / seg0[p].mean()
    return dict(u_change=(U - 1) * 100, p_change=(PR - 1) * 100, rca=(U - 1) / (PR - 1) if abs(PR - 1) > 1e-9 else np.nan)
b0, a1 = X.loc[WIN['Baseline'][0]:WIN['Baseline'][1]], X.loc[WIN['Acute'][0]:WIN['Acute'][1]]
R['rca_2026'] = {'implied_OVX_vs_WTI': amp(b0, a1, 'ovx', 'wti'), 'realised_WTI': amp(b0, a1, 'rv_wti', 'wti'),
                 'realised_Brent': amp(b0, a1, 'rv_brent', 'brent'), 'VIX_vs_WTI': amp(b0, a1, 'vix', 'wti'),
                 'GPR_vs_WTI': amp(b0, a1, 'gpr', 'wti')}

# ---------- Table B2: geopolitical supply episodes (same design) ----------
EP = [('Libya civil war', '2011-02-15'), ('Abqaiq–Khurais attack', '2019-09-16'), ('Russia–Ukraine invasion', '2022-02-24'),
      ('Israel–Iran twelve-day war', '2025-06-13'), ('Strait of Hormuz closure', '2026-03-02')]
NB, NA = 19, 31
idx = X.index
ep = []
for name, d in EP:
    t = idx.searchsorted(pd.Timestamp(d))
    s0, s1 = X.iloc[t - NB:t], X.iloc[t:t + NA]
    row = dict(episode=name, start=str(idx[t].date()), n_pre=len(s0), n_post=len(s1))
    for key, (u, p) in {'ovx': ('ovx', 'wti'), 'rv': ('rv_wti', 'wti'), 'vix': ('vix', 'wti')}.items():
        a_ = amp(s0, s1, u, p); row[f'{key}_chg'] = a_['u_change']; row['wti_chg'] = a_['p_change']; row[f'rca_{key}'] = a_['rca']
    row['brent_chg'] = (s1.brent.mean() / s0.brent.mean() - 1) * 100
    row['gpr_chg'] = (s1.gpr.mean() / s0.gpr.mean() - 1) * 100
    row['ovx_vix_ratio_chg'] = ((s1.ovx / s1.vix).mean() / (s0.ovx / s0.vix).mean() - 1) * 100
    ep.append(row)
T2 = pd.DataFrame(ep); T2.to_csv(os.path.join(O, 'tableB2_episodes.csv'), index=False, float_format='%.2f')
R['episodes'] = T2.to_dict('records')

# ---------- placebo distribution of implied RCA (all windows, material price moves) ----------
ov, wt = X.ovx.values, X.wti.values
pl = []
for t in range(NB, len(X) - NA):
    if X.index[t] >= pd.Timestamp('2026-01-01'): break
    p0, p1 = wt[t - NB:t].mean(), wt[t:t + NA].mean(); PR = p1 / p0
    if PR - 1 < 0.10: continue   # only windows with a price RISE of at least 10%
    U = ov[t:t + NA].mean() / ov[t - NB:t].mean()
    pl.append(dict(start=X.index[t], pr=PR - 1, rca=(U - 1) / (PR - 1)))
PL = pd.DataFrame(pl)
rca26 = R['rca_2026']['implied_OVX_vs_WTI']['rca']
R['placebo'] = dict(n=int(len(PL)), share_ge_2026=float((PL.rca >= rca26).mean()), median=float(PL.rca.median()),
                    p25=float(PL.rca.quantile(.25)), p75=float(PL.rca.quantile(.75)), share_gt1=float((PL.rca > 1).mean()),
                    share_neg=float((PL.rca < 0).mean()), first=str(PL.start.min().date()), last=str(PL.start.max().date()))
PL.to_csv(os.path.join(O, 'placebo_windows.csv'), index=False, float_format='%.4f')

# ---------- Table B3: does implied volatility respond more to oil returns in the crisis? ----------
Y = X.copy()
Y['dovx'] = 100 * np.log(Y.ovx).diff(); Y['dvix'] = 100 * np.log(Y.vix).diff()
Y['crisis'] = ((Y.index >= '2026-03-02') & (Y.index <= '2026-04-15')).astype(float)
Y['pos'] = Y.r_wti.clip(lower=0); Y['neg'] = Y.r_wti.clip(upper=0)
Y = Y.dropna(subset=['dovx', 'dvix', 'r_wti'])
reg = {}
specs = {
    '(1) Full sample': ['r_wti', 'dvix'],
    '(2) Crisis interaction': ['r_wti', 'dvix', 'crisis', 'r_wti_x_crisis'],
    '(3) Asymmetric + crisis': ['pos', 'neg', 'dvix', 'crisis', 'pos_x_crisis', 'neg_x_crisis'],
}
Y['r_wti_x_crisis'] = Y.r_wti * Y.crisis; Y['pos_x_crisis'] = Y.pos * Y.crisis; Y['neg_x_crisis'] = Y.neg * Y.crisis
Ys = Y.loc['2008-01-01':CUT]
for k, v in specs.items():
    m = sm.OLS(Ys.dovx, sm.add_constant(Ys[v])).fit(cov_type='HAC', cov_kwds={'maxlags': 5})
    reg[k] = dict(n=int(m.nobs), r2=float(m.rsquared), coef={c: float(m.params[c]) for c in m.params.index},
                  t={c: float(m.tvalues[c]) for c in m.params.index}, p={c: float(m.pvalues[c]) for c in m.params.index})
    if 'r_wti_x_crisis' in v:
        tt = m.t_test('r_wti + r_wti_x_crisis = 0'); reg[k]['net_crisis_slope'] = dict(b=float(tt.effect[0]), t=float(tt.tvalue.item()), p=float(tt.pvalue))
    if 'pos_x_crisis' in v:
        tp = m.t_test('pos + pos_x_crisis = 0'); tn = m.t_test('neg + neg_x_crisis = 0')
        reg[k]['net_pos'] = dict(b=float(tp.effect[0]), t=float(tp.tvalue.item()), p=float(tp.pvalue))
        reg[k]['net_neg'] = dict(b=float(tn.effect[0]), t=float(tn.tvalue.item()), p=float(tn.pvalue))
R['regressions'] = reg
R['reg_sample'] = dict(start=str(Ys.index.min().date()), end=str(Ys.index.max().date()))

# ---------- variance risk premium proxy: OVX minus realised WTI vol ----------
X['vrp'] = X.ovx - X.rv_wti
for k, (a, z) in WIN.items():
    R[f'vrp_{k}'] = float(X.vrp.loc[a:z].mean())
R['vrp_2015_2025_mean'] = float(X.vrp.loc['2015':'2025'].mean())
R['ovx_peak'] = (str(X.ovx.loc['2026-02-28':CUT].idxmax().date()), float(X.ovx.loc['2026-02-28':CUT].max()))
R['rv_wti_peak'] = (str(X.rv_wti.loc['2026-02-28':CUT].idxmax().date()), float(X.rv_wti.loc['2026-02-28':CUT].max()))
R['ovx_hist_max'] = (str(X.ovx.idxmax().date()), float(X.ovx.max()))
R['ovx_pre2026_max_ex2020'] = (str(X.ovx.loc[:'2025'].drop(X.loc['2020'].index).idxmax().date()), float(X.ovx.loc[:'2025'].drop(X.loc['2020'].index).max()))
# ---------- Table B4: robustness to window, volatility horizon and sample ----------
def placebo_share(nb, na, val):
    out = []
    for t in range(nb, len(X) - na):
        if X.index[t] >= pd.Timestamp('2026-01-01'): break
        PR = wt[t:t + na].mean() / wt[t - nb:t].mean()
        if PR - 1 < 0.10: continue
        out.append((ov[t:t + na].mean() / ov[t - nb:t].mean() - 1) / (PR - 1))
    out = np.array(out); return float((out >= val).mean()), int(len(out))
def net_slope(c0, c1, sample=None):
    Z = Y.copy(); Z['crisis'] = ((Z.index >= c0) & (Z.index <= c1)).astype(float); Z['rx'] = Z.r_wti * Z.crisis
    Z = Z.loc['2008-01-01':CUT]
    if sample == 'ex2020': Z = Z.drop(Z.loc['2020'].index)
    m = sm.OLS(Z.dovx, sm.add_constant(Z[['r_wti', 'dvix', 'crisis', 'rx']])).fit(cov_type='HAC', cov_kwds={'maxlags': 5})
    tt = m.t_test('r_wti + rx = 0'); return float(tt.effect[0]), float(tt.tvalue.item())
X['rv10_wti'] = r.wti.rolling(10).std() * np.sqrt(252); X['rv60_wti'] = r.wti.rolling(60).std() * np.sqrt(252)
rb = []; b0 = X.loc[WIN['Baseline'][0]:WIN['Baseline'][1]]
variants = [('Main: acute 2 Mar–15 Apr', '2026-03-02', '2026-04-15', 'rv_wti', None),
            ('Acute ends 31 Mar', '2026-03-02', '2026-03-31', 'rv_wti', None),
            ('Acute ends 30 Apr', '2026-03-02', '2026-04-30', 'rv_wti', None),
            ('Realised vol, 10-day', '2026-03-02', '2026-04-15', 'rv10_wti', None),
            ('Realised vol, 60-day', '2026-03-02', '2026-04-15', 'rv60_wti', None),
            ('Regression excl. 2020', '2026-03-02', '2026-04-15', 'rv_wti', 'ex2020')]
for lab, c0, c1, rvc, smp in variants:
    s1 = X.loc[c0:c1]; imp = amp(b0, s1, 'ovx', 'wti'); rea = amp(b0, s1, rvc, 'wti')
    sh, npl = placebo_share(len(b0), len(s1), imp['rca']); b, t = net_slope(c0, c1, smp)
    rb.append(dict(variant=lab, n_acute=len(s1), wti_chg=imp['p_change'], rca_implied=imp['rca'], rca_realised=rea['rca'],
                   placebo_share=sh, placebo_n=npl, net_slope=b, net_t=t))
T4 = pd.DataFrame(rb); T4.to_csv(os.path.join(O, 'tableB4_robustness.csv'), index=False, float_format='%.3f')
R['robustness'] = T4.to_dict('records')
json.dump(R, open(os.path.join(O, 'resultsB.json'), 'w'), indent=1, default=lambda o: o if not isinstance(o, (np.floating,)) else float(o))

# ---------- figures ----------
BLUE, ORANGE, AQUA, INK, INK2 = '#257de0', '#f47230', '#00b894', '#191919', '#666666'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': .6, 'axes.edgecolor': '#999999',
                     'xtick.color': INK2, 'ytick.color': INK2})
seg = X.loc['2026-01-02':CUT]
fig, ax = plt.subplots(2, 1, figsize=(7.2, 5.6), sharex=True)
for a in ax:
    a.axvspan(pd.Timestamp('2026-02-01'), pd.Timestamp('2026-02-27'), color='#efefef', lw=0)
    a.axvspan(pd.Timestamp('2026-02-28'), pd.Timestamp('2026-04-15'), color='#f8dccd', lw=0, alpha=.55)
base = X.loc['2026-02-01':'2026-02-27'].mean()
for c, col, ls, lab in [('wti', INK, '-', 'WTI price'), ('ovx', BLUE, '-', 'OVX (implied)'), ('rv_wti', ORANGE, '--', 'Realised WTI volatility'), ('vix', AQUA, ':', 'VIX')]:
    ax[0].plot(seg.index, 100 * seg[c] / base[c], color=col, ls=ls, lw=2, label=lab)
ax[0].axhline(100, color=INK2, lw=.8); ax[0].set_ylabel('Index, Feb 2026 mean = 100'); ax[0].legend(frameon=False, ncol=2, fontsize=8)
ax[0].set_title('(a) Prices and uncertainty measures relative to the February baseline', loc='left', fontsize=9)
ax[1].plot(seg.index, seg.ovx, color=BLUE, lw=2, label='OVX'); ax[1].plot(seg.index, seg.rv_wti, color=ORANGE, lw=2, ls='--', label='Realised WTI vol (20-day, ann.)')
ax[1].set_ylabel('% (annualised)'); ax[1].legend(frameon=False, fontsize=8)
ax[1].set_title('(b) Implied versus realised volatility', loc='left', fontsize=9)
ax[1].xaxis.set_major_formatter(mdates.DateFormatter('%d %b')); ax[1].xaxis.set_major_locator(mdates.MonthLocator())
fig.tight_layout(); fig.savefig(os.path.join(O, 'figB1_uncertainty.png'), dpi=300); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 3.3))
clip = PL.rca.clip(-3, None)
ax.hist(clip, bins=60, color=BLUE, edgecolor='white', linewidth=.5)
ax.axvline(rca26, color=INK, lw=1.6, ls='--'); ax.text(rca26 + .1, ax.get_ylim()[1] * .85, f'2026 Hormuz\n(implied RCA = {rca26:.2f})', fontsize=8)
ax.axvline(1, color=INK2, lw=.8, ls=':')
ax.set_xlabel('Implied-volatility RCA, windows with a WTI price rise ≥ 10% (2007–2025; values below −3 shown at −3)'); ax.set_ylabel('Windows')
fig.tight_layout(); fig.savefig(os.path.join(O, 'figB2_placebo.png'), dpi=300); plt.close(fig)
print(json.dumps({k: R[k] for k in ['rca_2026', 'placebo', 'ovx_peak', 'rv_wti_peak', 'ovx_hist_max', 'ovx_pre2026_max_ex2020']}, indent=1, default=float))
print(T2.round(2).to_string())
for k, v in reg.items(): print(k, v['n'], round(v['r2'], 3), {c: (round(v['coef'][c], 3), round(v['t'][c], 2)) for c in v['coef']})
print({k: round(R[k], 2) for k in R if k.startswith('vrp')})
