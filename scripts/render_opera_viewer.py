"""Render the interactive atlas next to the verified, archived scientific HTML."""

import hashlib
import json
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "cases/benguerir-opera-history"


def render():
    output = CASE / "output"
    source = (output / "index.html").read_bytes()
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    index = next(row for row in manifest["outputs"] if row["path"] == "index.html")
    if hashlib.sha256(source).hexdigest() != index["sha256"]:
        raise ValueError("Published scientific atlas differs from its manifest")
    script = (CASE / "atlas_zoom.js").read_text(encoding="utf-8")
    html = source.decode("utf-8")
    if (output / "portfolio/index.html").is_file():
        html = html.replace("</header>", '<p><a href="portfolio/index.html">Résultats de l’étude et témoins appariés</a></p>\n</header>', 1)
    if html.count("</body>") != 1 or "</script" in script.lower():
        raise ValueError("Unexpected HTML or viewer source")
    section = CASE.parent / "benguerir-opera-robustness" / "site" / "section.html"
    if section.is_file():                      # robustness results first, then the unchanged scientific atlas
        if html.count("<main>") != 1:
            raise ValueError("Unexpected atlas structure")
        html = html.replace("<main>", "<main>" + chr(10) + section.read_text(encoding="utf-8")
                            + chr(10) + '<h2 id="atlas" tabindex="-1">Atlas des cartes 2020–2025</h2>', 1)
    target = output / "atlas-interactif.html"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(html.replace("</body>", f"<script>\n{script}\n</script>\n</body>"),
                         encoding="utf-8", newline="\n")
    temporary.replace(target)
    print(json.dumps({"run_id": manifest["run_id"], "source_sha256": index["sha256"],
                      "viewer_sha256": hashlib.sha256(target.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    render()
