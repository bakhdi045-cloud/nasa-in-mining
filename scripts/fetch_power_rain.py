"""Daily IMERG precipitation (NASA POWER, IMERG_PRECTOT, UTC days) around the Benguerir footprint (amendment 1.0.1). No account.

Writes cases/benguerir-opera-robustness/inputs/power_imerg/<lat>_<lon>.json (raw responses) and power_provenance.json.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

import requests
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cases/benguerir-opera-robustness/inputs/power_imerg"
ZONES = ROOT / "cases/benguerir-public-pilot/output/zones.geojson"
URL = "https://power.larc.nasa.gov/api/temporal/daily/point"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    c = shape(next(f for f in json.loads(ZONES.read_text(encoding="utf-8"))["features"] if f["id"] == "study")["geometry"]).centroid
    prov = {"endpoint": URL, "parameter": "IMERG_PRECTOT", "community": "AG", "centroid": [c.x, c.y], "points": []}
    for dy in (-0.1, 0.0, 0.1):
        for dx in (-0.1, 0.0, 0.1):
            lat, lon = round(c.y + dy, 4), round(c.x + dx, 4)
            params = {"parameters": "IMERG_PRECTOT", "community": "AG", "latitude": lat, "longitude": lon, "start": "20200520", "end": "20250831", "format": "JSON", "time-standard": "UTC"}
            for i in range(4):
                r = requests.get(URL, params=params, timeout=180)
                if r.status_code == 200:
                    break
                time.sleep(5 * (i + 1))
            r.raise_for_status()
            path = OUT / f"{lat:+.4f}_{lon:+.4f}.json"
            path.write_text(json.dumps(r.json(), sort_keys=True), encoding="utf-8", newline="\n")
            prov["points"].append({"lat": lat, "lon": lon, "main": dx == 0 and dy == 0, "request": params, "file": path.relative_to(ROOT).as_posix(),
                                   "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "read_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            print(lat, lon, "ok")
    (OUT.parent / "power_provenance.json").write_text(json.dumps(prov, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
