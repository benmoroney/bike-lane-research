"""Approximate neighborhood labels for trip endpoints (nearest community-area centroid,
hand-entered approximate centroids; plus custom boxes for Chinatown and the Halsted business
district). APPROXIMATE: replace with the official community-area polygons (Chicago Data Portal
igwz-8jzy) when the portal is reachable."""
import numpy as np
CA = {
 'Loop': (41.881, -87.627), 'Near South Side': (41.856, -87.624), 'Near West Side': (41.874, -87.668),
 'Near North Side': (41.900, -87.634), 'Lower West Side (Pilsen)': (41.852, -87.666),
 'Armour Square': (41.835, -87.633), 'Bridgeport': (41.837, -87.651), 'McKinley Park': (41.831, -87.673),
 'Douglas': (41.835, -87.618), 'Oakland': (41.823, -87.603), 'Grand Boulevard': (41.813, -87.617),
 'Fuller Park': (41.809, -87.632), 'Kenwood': (41.809, -87.594), 'Hyde Park': (41.794, -87.593),
 'Washington Park': (41.793, -87.618), 'New City': (41.808, -87.657), 'Brighton Park': (41.819, -87.699),
 'Lincoln Park': (41.921, -87.649), 'Lake View': (41.943, -87.655), 'West Town': (41.900, -87.677),
 'Logan Square': (41.923, -87.702), 'North Lawndale': (41.858, -87.716), 'South Lawndale': (41.844, -87.712),
 'Woodlawn': (41.778, -87.597), 'Englewood': (41.778, -87.645), 'Uptown': (41.966, -87.656),
 'Lincoln Square': (41.968, -87.689), 'Edgewater': (41.987, -87.661), 'Rogers Park': (42.010, -87.670),
 'North Center': (41.948, -87.680), 'Avondale': (41.939, -87.711), 'Humboldt Park': (41.903, -87.721),
 'East Garfield Park': (41.881, -87.703), 'Gage Park': (41.795, -87.696), 'Archer Heights': (41.811, -87.726),
 'South Shore': (41.763, -87.577), 'Greater Grand Crossing': (41.762, -87.615),
}
NAMES = np.array(list(CA)); LAT = np.array([v[0] for v in CA.values()]); LNG = np.array([v[1] for v in CA.values()])
CHINATOWN = (41.846, 41.856, -87.640, -87.628)
HALSTED_BD = (41.8273, 41.8446, -87.6500, -87.6430)   # Halsted +/- ~250 m, 26th St to 37th St

def inbox(lat, lng, b):
    return (lat >= b[0]) & (lat <= b[1]) & (lng >= b[2]) & (lng <= b[3])

def label(lat, lng):
    lat = np.asarray(lat, float); lng = np.asarray(lng, float)
    dd = ((lat[:, None] - LAT) * 111) ** 2 + ((lng[:, None] - LNG) * 83) ** 2
    out = NAMES[np.nanargmin(np.where(np.isnan(dd), np.inf, dd), axis=1)].astype(object)
    far = np.sqrt(np.nanmin(np.where(np.isnan(dd), np.inf, dd), axis=1)) > 3.5
    out[far] = 'Other / suburbs'
    out[np.isnan(lat)] = 'Unknown'
    out[inbox(lat, lng, CHINATOWN)] = 'Chinatown'
    out[inbox(lat, lng, HALSTED_BD)] = 'Halsted business district (26th-37th)'
    return out

def corridor(lat, lng):
    """Heuristic approach corridor to Rate Field from an endpoint (straight-line direction only)."""
    lat = np.asarray(lat, float); lng = np.asarray(lng, float)
    r = np.full(lat.shape, 'East/South (outside proposal)', dtype=object)
    r[(lng < -87.655) & (lat < 41.846)] = 'West: via 35th St / 31st St (35th St PBL proposed Halsted-Ashland)'
    r[(lng >= -87.655) & (lng < -87.642) & (lat >= 41.836)] = 'North-west: via Halsted (PBL proposed 26th-39th) / Union'
    r[(lng < -87.655) & (lat >= 41.846)] = 'North-west: via Halsted (PBL proposed 26th-39th) / Union'
    r[(lng >= -87.642) & (lat >= 41.840)] = 'North: via Wentworth/State/Federal (26th St curb segments)'
    r[(lng >= -87.655) & (lng < -87.642) & (lat < 41.836)] = 'Local Bridgeport (Emerald/Union/Halsted local)'
    r[np.isnan(lat)] = 'Unknown'
    return r
