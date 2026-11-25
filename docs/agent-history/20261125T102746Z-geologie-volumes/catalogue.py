"""Read NASA CMR footprints and compare them with the published study polygon."""
from collections import Counter
import json
from pathlib import Path

import requests
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

root = Path(__file__).resolve().parents[3]
path = root / "cases/benguerir-opera-history/output/zones.geojson"
features = json.loads(path.read_text(encoding="utf-8"))["features"]
mine = shape(next(f["geometry"] for f in features if f["id"] == "study"))
query = {
    "short_name": "AST14DEM", "version": "004",
    "temporal": "2018-01-01T00:00:00Z,2025-12-31T23:59:59Z",
    "bounding_box": ",".join(map(str, mine.bounds)), "page_size": 200,
}
response = requests.get("https://cmr.earthdata.nasa.gov/search/granules.json", params=query, timeout=30)
response.raise_for_status()
entries = response.json()["feed"]["entry"]
assert len(entries) == int(response.headers["CMR-Hits"]), "Plusieurs pages à parcourir"
rows = []
for entry in entries:
    polygons = []
    for group in entry["polygons"]:
        for ring in group:
            coords = list(map(float, ring.split()))
            polygons.append(Polygon(zip(coords[1::2], coords[0::2])))
    footprint = unary_union(polygons)
    rows.append({"id": entry["id"], "product": entry["title"], "acquired": entry["time_start"],
                 "full_footprint": footprint.covers(mine),
                 "approximate_footprint_pct": round(100 * footprint.intersection(mine).area / mine.area, 1)})
print(json.dumps({"catalogue": response.url, "total_records": len(rows),
                  "years": dict(sorted(Counter(r["acquired"][:4] for r in rows).items())),
                  "records": sorted(rows, key=lambda r: (r["acquired"], r["id"]))}, indent=2))
