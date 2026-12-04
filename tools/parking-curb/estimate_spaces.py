"""Order-of-magnitude estimate of curb parking affected by the CDOT Bridgeport proposal.
NOT CDOT data. All inputs are assumptions stated below; replace with CDOT counts when released.
Run: python3 -I estimate_spaces.py > ../../data/processed/parking-curb/space_estimate.csv
"""
FT_PER_MILE = 5280
# usable_share: fraction of curb that is legal parking after intersections, driveways,
# hydrants, bus stops, alleys (assumption range).
SCEN = {"low": dict(usable=0.55, parallel_ft=22, angle_ft=12),
        "high": dict(usable=0.70, parallel_ft=20, angle_ft=10)}
SEGMENTS = [  # (name, length_mi, sides affected) lengths from press reports
    ("Halsted 26th-Pershing, one side removed", 1.5, 1),
    ("35th Ashland-Halsted, one side removed", 1.0, 1),
]
EMERALD_BLOCK_FT = 600  # 1/8-mile Chicago block (660 ft) minus ~60 ft cross-street (assumption)
print("item,scenario,spaces")
for name, mi, sides in SEGMENTS:
    for s, p in SCEN.items():
        n = mi * FT_PER_MILE * sides * p["usable"] / p["parallel_ft"]
        print(f"{name},{s},{round(n)}")
for s, p in SCEN.items():
    usable = EMERALD_BLOCK_FT * p["usable"]
    gain = usable / p["angle_ft"] - usable / p["parallel_ft"]
    print(f"Emerald net gain per block (parallel->back-in angle one side),{s},{round(gain)}")
# Full-length scenario: if Emerald converted 26th->Pershing (13 one-eighth-mile blocks; length NOT confirmed by CDOT)
for s, p in SCEN.items():
    usable = EMERALD_BLOCK_FT * p["usable"]
    gain = usable / p["angle_ft"] - usable / p["parallel_ft"]
    print(f"Emerald net gain if 13 blocks converted (hypothetical),{s},{round(gain*13)}")
