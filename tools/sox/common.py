"""Shared helpers for the sox-gameday analysis."""
import numpy as np, pandas as pd
R800 = 800  # metres
CORE_STATIONS = ['Wentworth Ave & 35th St', 'Wentworth Ave & 33rd St', 'State St & 35th St', 'Wallace St & 35th St']

def load(work):
    d = pd.read_parquet(f'{work}/ballpark_trips.parquet')
    d['end_core'] = d.end_station_name.isin(CORE_STATIONS)
    d['start_core'] = d.start_station_name.isin(CORE_STATIONS)
    # sensitivity: any trip (docked or dockless) whose coordinates fall within 800 m
    d['end_800'] = d.d_end < R800
    d['start_800'] = d.d_start < R800
    return d

def schedule(path):
    s = pd.read_csv(path)
    s = s[s.site == 'CHI12'].copy()
    s['t0'] = pd.to_datetime(s.date + ' ' + s.start_time_local)
    s['tend'] = s.t0 + pd.to_timedelta(s.duration_min.astype(float), unit='min')
    g = s.groupby('date').agg(t0=('t0', 'min'), tend=('tend', 'max'), game_type=('game_type', 'last'),
                              opponent=('opponent', 'first'), attendance=('attendance', 'sum'),
                              n_games=('game_id', 'size')).reset_index()
    g['date'] = pd.to_datetime(g.date)
    return g
