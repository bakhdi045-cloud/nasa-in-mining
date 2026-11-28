"""Control zones of amendment 1.0.4: the three largest connected areas first opened in 2016 and in 2017 by the published
calculation 20261128T163659827801Z (amendment 1.0.3). Photo-interpretation of the summer composites shows these surfaces
already present in 2015; the amended model is checked on them, and no training rectangle may touch them.

Run once from the repository root, before the amended calculation:  .venv/Scripts/python.exe scripts/build_zones_controle.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nasa_in_mining.mining.export import write_geotiff  # noqa: E402

CASE = ROOT / "cases/benguerir-suivi-surfaces"
SOURCE = CASE / "output/evolution/annee-ouverture.tif"
RUN = "20261128T163659827801Z"


def main():
    meta = json.loads((CASE / "output/evolution/manifest.json").read_text(encoding="utf-8"))
    if meta["derive_de"] != RUN:
        raise SystemExit(f"la carte d'ouverture publiée ne vient plus du calcul {RUN}")
    with rasterio.open(SOURCE) as ds:
        opening, transform = ds.read(1), ds.transform
    zones = np.zeros(opening.shape, "uint8")
    rows, zid = [], 0
    for year in (2016, 2017):
        lab, n = ndimage.label(opening == year)          # 4-connectivity
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        for k in np.argsort(sizes)[::-1][:3]:
            zid += 1
            mask = lab == k + 1
            zones[mask] = zid
            r, c = np.nonzero(mask)
            rows.append({"id": zid, "annee_ouverture_1_0_3": year, "surface_ha": float(mask.sum() * 0.01),
                         "box": [int(c.min()), int(r.min()), int(c.max()) + 1, int(r.max()) + 1]})
    out = CASE / "zones-controle-1.0.4.tif"
    write_geotiff(out, zones, transform, 32629, nodata=0, tags={"source": f"annee-ouverture.tif du calcul {RUN}",
                                                                "definition": "3 plus grandes composantes connexes (4-connexité) ouvertes en 2016 puis en 2017"})
    (CASE / "zones-controle-1.0.4.json").write_text(json.dumps({
        "source": f"cases/benguerir-suivi-surfaces/output/evolution/annee-ouverture.tif (calcul {RUN})",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "raster": "zones-controle-1.0.4.tif", "raster_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "zones": rows}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(rows, ensure_ascii=False))


if __name__ == "__main__":
    main()
