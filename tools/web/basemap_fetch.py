"""Fetch raw inputs for the basemap from the Chicago Data Portal into the scratchpad (cached).
Run: .venv/bin/python tools/web/basemap_fetch.py [rawdir]"""
import sys, os, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools/chicago-data-mcp'))
import soda

RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1000/s/539581188030/scratchpad/basemap/raw'
os.makedirs(RAW, exist_ok=True)
BOX = "within_box(the_geom,41.880,-87.712,41.795,-87.603)"   # study bbox + ~1 km margin

def q(ds, params):
    for i in range(5):
        try:
            return soda.query(ds, "&".join(f"{k}={v}" for k, v in params.items()))
        except Exception as e:
            print('retry', ds, e); time.sleep(5 * (i + 1))
    raise RuntimeError(ds)

def paged(ds, params, page=2000):
    out, off = [], 0
    while True:
        p = dict(params); p.update({"$limit": str(page), "$offset": str(off)})
        r = q(ds, p); out += r
        if len(r) < page: return out
        off += page

def save(name, ds, params, paging=False):
    fn = os.path.join(RAW, name + '.json')
    if os.path.exists(fn): print('cached', fn); return
    data = paged(ds, params) if paging else q(ds, params)
    json.dump(data, open(fn, 'w')); print(name, len(data))

# Street Center Lines (portal page 6imu-meau; tabular source pr57-gg9e "transportation")
save('centerlines', 'pr57-gg9e', {"$select": "trans_id,fnode_id,tnode_id,pre_dir,street_nam,street_typ,class,status,tiered,f_cross,t_cross,l_f_add,l_t_add,r_f_add,r_t_add,the_geom",
                                  "$where": BOX, "$order": "trans_id"}, paging=True)
save('ward11', 'p293-wvbd', {"$where": "ward=11"})

save('areas', 'igwz-8jzy', {"$where": "area_numbe in (33,34,59,60)"})
save('hydro', 'knfe-65pw', {"$where": BOX})
save('cta_stops', '8pix-ypme', {"$where": "station_name in ('Halsted','Sox-35th','Cermak-Chinatown','35th/Archer','Ashland')"})
save('parks', 'ejsh-fztr', {"$select": "park,park_no,location,acres,the_geom",
                             "$where": "upper(park) like '%MCGUANE%' OR upper(park) like '%PALMISANO%'"})
save('parks_fac', 'eix4-gf83', {"$where": "upper(park) like '%MCGUANE%' OR upper(park) like '%PALMISANO%'"})
save('bldgs', 'syp8-uezg', {"$select": "bldg_id,f_add1,t_add1,pre_dir1,st_name1,st_type1,stories,shape_area,the_geom",
                            "$where": "(st_name1='HALSTED' AND f_add1<=3518 AND t_add1>=3518 AND pre_dir1='S') OR (st_name1='35TH' AND f_add1<=333 AND t_add1>=333 AND pre_dir1='W')"})
save('vz_oneil', 'gzaz-isa6', {"$where": "crash_location='3234 S HALSTED ST'"})
save('oneway', 'pr57-gg9e', {"$select": "trans_id,street_nam,oneway_dir,dir_travel,l_f_add,r_f_add,f_cross,t_cross",
                             "$where": "street_nam in ('UNION','EMERALD','HALSTED','35TH','26TH') AND " + BOX, "$limit": "2000"})
