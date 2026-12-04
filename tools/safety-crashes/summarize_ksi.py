"""Summarize crash_summary_2018_2026.csv into per-area yearly tables (crashes, injuries, KSI by mode/age)."""
import pandas as pd, sys
src = sys.argv[1] if len(sys.argv) > 1 else 'data/processed/safety-crashes'
d = pd.read_csv(f'{src}/crash_summary_2018_2026.csv')
for area in d.area.unique():
    a = d[d.area == area]
    base = a[a.metric.isin(['crashes', 'injuries_total'])].pivot(index='year', columns='metric', values='count')
    p = a[a.metric.str.contains(r'\|')].copy()
    p[['ptype', 'age', 'sev']] = p.metric.str.split('|', expand=True)
    k = p[p.sev.isin(['fatal', 'serious'])]
    t = k.pivot_table(index='year', columns='sev', values='count', aggfunc='sum')
    t['KSI'] = t.sum(axis=1)
    for lab, m in [('ped_KSI', k.ptype == 'PEDESTRIAN'), ('bike_KSI', k.ptype == 'BICYCLE'),
                   ('under18_KSI', k.age == '<18'), ('65plus_KSI', k.age == '65+')]:
        t[lab] = k[m].groupby('year')['count'].sum()
    out = base.join(t).fillna(0).astype(int)
    out.to_csv(f'{src}/ksi_by_year_{area.split("(")[0]}.csv')
    print('=====', area); print(out.to_string())
    print('2021-2025 totals:', out.loc[2021:2025].sum().to_dict())
