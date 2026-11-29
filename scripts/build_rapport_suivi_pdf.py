"""Detailed PDF report on the mine-works monitoring of Benguerir, built from the published files of the repository.

Every number is read from the published outputs (no figure is typed by hand except the method descriptions):
cases/benguerir-suivi-surfaces/output, cases/benguerir-secteurs-reconnaissance/output and the amendments.
Requires reportlab and matplotlib (not dependencies of the project); run with a Python that has them:
    python scripts/build_rapport_suivi_pdf.py   ->  docs/rapports/rapport-suivi-travaux-benguerir.pdf
"""
import json
import subprocess
import tempfile
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (BaseDocTemplate, Frame, Image as RLImage, KeepTogether, NextPageTemplate, PageBreak,  # noqa: E402
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SUIVI = ROOT / "cases/benguerir-suivi-surfaces"
OUT_S = SUIVI / "output"
SECT = ROOT / "cases/benguerir-secteurs-reconnaissance/output"
ATLAS = ROOT / "cases/benguerir-opera-history/output/optique"
HIST = ROOT / "docs/agent-history"
DEST = ROOT / "docs/rapports/rapport-suivi-travaux-benguerir.pdf"

FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONTS / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONTS / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONTS / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONTS / "arialbi.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

INK, INK2, RULE = colors.HexColor("#1d2a30"), colors.HexColor("#56646b"), colors.HexColor("#c9d0d3")
BLUE, ORANGE, GREEN, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6"

S = {
    "title": ParagraphStyle("title", fontName="Arial-Bold", fontSize=26, leading=31, textColor=INK, spaceAfter=10),
    "subtitle": ParagraphStyle("subtitle", fontName="Arial", fontSize=13, leading=18, textColor=INK2, spaceAfter=18),
    "h1": ParagraphStyle("h1", fontName="Arial-Bold", fontSize=16, leading=20, textColor=INK, spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=12, leading=15, textColor=INK, spaceBefore=10, spaceAfter=5),
    "body": ParagraphStyle("body", fontName="Arial", fontSize=9.6, leading=13.6, textColor=INK, spaceAfter=6),
    "small": ParagraphStyle("small", fontName="Arial", fontSize=8.2, leading=11, textColor=INK2, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Arial", fontSize=8.2, leading=10.4, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Arial-Bold", fontSize=8.2, leading=10.4, textColor=INK),
    "bullet": ParagraphStyle("bullet", fontName="Arial", fontSize=9.6, leading=13.4, textColor=INK, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "box": ParagraphStyle("box", fontName="Arial", fontSize=9.4, leading=13, textColor=INK, backColor=colors.HexColor("#f6ede0"),
                          borderColor=colors.HexColor("#d9b98a"), borderWidth=0.6, borderPadding=7, spaceBefore=6, spaceAfter=10),
    "caption": ParagraphStyle("caption", fontName="Arial-Italic", fontSize=8.2, leading=10.5, textColor=INK2, alignment=TA_CENTER, spaceAfter=10),
    "toc1": ParagraphStyle("toc1", fontName="Arial", fontSize=10.5, leading=16, leftIndent=0),
    "toc2": ParagraphStyle("toc2", fontName="Arial", fontSize=9, leading=13, leftIndent=14, textColor=INK2),
}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def fr(v, d=0):
    if v is None:
        return "—"
    s = f"{v:,.{d}f}".replace(",", "\u202f").replace(".", ",")
    return s


def pct(v, d=0):
    return "—" if v is None else f"{fr(100 * v, d)}\u202f%"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


class Doc(BaseDocTemplate):
    def __init__(self, path, **kw):
        super().__init__(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.1 * cm, bottomMargin=1.8 * cm,
                         title="Suivi des travaux miniers à Benguerir — rapport détaillé", author="Projet étudiant nasa-in-mining", **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate("cover", [frame]), PageTemplate("page", [frame], onPage=self.decorate)])
        self._h = 0

    def beforeDocument(self):
        self._h = 0           # same bookmark keys on every pass, so the table of contents converges

    def decorate(self, canv, doc):
        canv.saveState()
        canv.setFont("Arial", 7.8)
        canv.setFillColor(INK2)
        canv.drawString(2 * cm, A4[1] - 1.3 * cm, "Suivi des travaux miniers à Benguerir — rapport détaillé")
        canv.drawRightString(A4[0] - 2 * cm, A4[1] - 1.3 * cm, "Projet étudiant · données publiques · cartes provisoires")
        canv.setStrokeColor(RULE)
        canv.line(2 * cm, A4[1] - 1.45 * cm, A4[0] - 2 * cm, A4[1] - 1.45 * cm)
        canv.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"{doc.page}")
        canv.restoreState()

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            level = 0 if f.style.name == "h1" else 1
            key = f"h{self._h}"
            self._h += 1
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, f.getPlainText(), self.page, key))


def clean(text):
    return text.replace("‑", "-")


def P(text, style="body"):
    return Paragraph(clean(text), S[style])


def bullets(items):
    return [Paragraph(clean(t), S["bullet"], bulletText="•") for t in items]


def table(rows, widths, header=True, align_right_from=1, zebra=True, font=8.2):
    data = [[c if not isinstance(c, str) else Paragraph(clean(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8ecee")), ("LINEBELOW", (0, 0), (-1, 0), 0.8, INK2)]
    if zebra:
        for i in range(2 if header else 1, len(rows), 2):
            st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f7f8f8")))
    t.setStyle(TableStyle(st))
    return t


def compact(path, max_px=1500):
    """Photos and screenshots go in as JPEG (charts stay PNG): keeps the PDF light."""
    path = Path(path)
    if path.suffix.lower() == ".png" and not path.name.startswith("chart-"):
        im = Image.open(path).convert("RGB")
        im.thumbnail((max_px, max_px * 3))
        out = Path(tempfile.gettempdir()) / f"rapport-{abs(hash(str(path)))}.jpg"
        im.save(out, quality=82, optimize=True)
        return out
    return path


def img(path, width, caption=None):
    path = compact(path)
    im = Image.open(path)
    w, h = im.size
    out = [RLImage(str(path), width=width, height=width * h / w)]
    if caption:
        out.append(P(caption, "caption"))
    return KeepTogether(out)


def main():
    tmp = Path(tempfile.mkdtemp())
    r = load(OUT_S / "resume.json")
    evo = load(OUT_S / "evolution/evolution.json")
    pub = load(OUT_S / "publication.json") if (OUT_S / "publication.json").exists() else None
    sec = load(SECT / "secteurs.json")
    labels = load(SUIVI / "etiquettes.json")
    amend = {v: load(SUIVI / f"amendement-{v}.json") for v in ("1.0.1", "1.0.2", "1.0.3", "1.0.4", "1.0.5", "1.0.6")}
    surf = r["surfaces"]
    years = r["annees"]
    masked = set(pub["masque"]["annees"]) if pub else set()
    last = surf[-1]
    first_cum = next(x for x in surf if x["exploitee_cumulee_ha"] is not None)
    opened = [x for x in surf if x["nouvelle_exploitee_ha"] is not None]
    rate = sum(x["nouvelle_exploitee_ha"] for x in opened) / len(opened)
    recent = [x for x in opened if x["annee"] >= 2019]
    rate_recent = sum(x["nouvelle_exploitee_ha"] for x in recent) / len(recent)
    last_cum = last["exploitee_cumulee_ha"]
    head = git("rev-parse", "--short", "HEAD")

    # ---------------------------------------------------------------- figures
    ys = [x["annee"] for x in surf]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    cum = [x["exploitee_cumulee_ha"] / 100 if x["exploitee_cumulee_ha"] is not None else np.nan for x in surf]
    ax.plot(ys[:-1], cum[:-1], color=BLUE, marker="o", lw=2, label="Exploitée cumulée (km²)")
    ax.set_ylabel("km²")
    ax2 = ax.twinx()
    ax2.bar([x["annee"] for x in opened], [x["nouvelle_exploitee_ha"] for x in opened], color=BLUE, alpha=0.25, width=0.6, label="Ouverture confirmée (ha)")
    ax2.set_ylabel("ha / an")
    ax2.spines["top"].set_visible(False)
    for x in opened:
        ax2.text(x["annee"], x["nouvelle_exploitee_ha"] + 8, fr(x["nouvelle_exploitee_ha"]), ha="center", fontsize=7, color="#33505f")
    ax.set_xticks(ys)
    ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax2.set_ylim(0, max(x["nouvelle_exploitee_ha"] for x in opened) * 1.25)
    ax.legend(h1 + h2, l1 + l2, loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(tmp / "chart-cumul.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    ax.plot(ys, [x["residus_ha"] / 100 for x in surf], color=ORANGE, marker="o", lw=2, label="Verses (résidus)")
    ax.plot(ys, [np.nan if x["annee"] in masked else x["remaniee_lisse_ha"] / 100 for x in surf], color=GREEN, marker="o", lw=2, label="Surface remaniée lisse")
    ax.plot(ys, [x["classe_4_ha"] / 100 for x in surf], color=VIOLET, marker="o", lw=2, label="Installations et stocks")
    ax.set_ylabel("km²"); ax.set_xticks(ys); ax.set_ylim(0, None)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.15))
    fig.tight_layout(); fig.savefig(tmp / "chart-types.png", dpi=200); plt.close(fig)

    tr = evo["transitions"]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    xs = np.arange(len(tr))
    for k, (name, col, off) in enumerate((("Ouverture", BLUE, -0.27), ("Mise en résidus", ORANGE, 0), ("Nivellement", GREEN, 0.27))):
        vals = [t[f"t{k + 1}_ha"] if t[f"t{k + 1}_ha"] is not None else np.nan for t in tr]
        ax.bar(xs + off, vals, width=0.26, color=col, label=name)
    ax.set_xticks(xs); ax.set_xticklabels([f"{t['de']}→{t['a']}" for t in tr], fontsize=7)
    ax.set_ylabel("ha"); ax.set_ylim(0, np.nanmax([t[f"t{k}_ha"] or 0 for t in tr for k in (1, 2, 3)]) * 1.12)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.16))
    fig.tight_layout(); fig.savefig(tmp / "chart-changes.png", dpi=200); plt.close(fig)

    cmp_ = sec["comparaison"]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.3))
    names = ["A (proposée)", "B (plus grande)", "C (hasard)"]
    for ax, key, title in zip(axs, ("situations_couvertes", "paires_contigues", "verses_dernier_ete_ha"), ("Situations couvertes", "Paires contiguës", "Verses 2025 (ha)")):
        vals = [cmp_["A"][key], cmp_["B"][key], cmp_["C"][key]["mediane"]]
        err = [[0, 0, cmp_["C"][key]["mediane"] - cmp_["C"][key]["q1"]], [0, 0, cmp_["C"][key]["q3"] - cmp_["C"][key]["mediane"]]]
        ax.bar(range(3), vals, color=[BLUE, ORANGE, "#9aa5aa"], yerr=err, capsize=3)
        ax.set_xticks(range(3)); ax.set_xticklabels(names, fontsize=6.6); ax.set_title(title, fontsize=8.5)
        for i, v in enumerate(vals):
            ax.text(i, v, fr(v), ha="center", va="bottom", fontsize=7)
    fig.tight_layout(); fig.savefig(tmp / "chart-methods.png", dpi=200); plt.close(fig)

    # maps: opening year over the 2025 composite, and the 2025 classes, cropped to the counting domain
    base = Image.open(ATLAS / f"ete-{years[-1]}.png").convert("RGBA")
    mask = Image.open(OUT_S / "hors-domaine.png").convert("RGBA")
    a = np.array(mask)[..., 3]
    rows_, cols_ = np.nonzero(a == 0)
    box = (int(cols_.min()), int(rows_.min()), int(cols_.max()) + 1, int(rows_.max()) + 1)
    for name, overlay in (("ouverture", OUT_S / "evolution/annee-ouverture.png"), ("classes", OUT_S / f"evolution/affichage-classes-{years[-1]}.png")):
        im = Image.alpha_composite(Image.alpha_composite(base, Image.open(overlay).convert("RGBA")), mask).crop(box)
        im.thumbnail((1100, 1400))
        im.convert("RGB").save(tmp / f"map-{name}.png")
    # sectors map: 2025 composite + classes + the five cells
    from PIL import ImageDraw
    im = Image.alpha_composite(base, Image.open(OUT_S / f"evolution/affichage-classes-{years[-1]}.png").convert("RGBA").point(lambda v: v))
    im = Image.alpha_composite(im, mask)
    d = ImageDraw.Draw(im)
    secs = {s["id"]: s for s in sec["secteurs"]}
    colmap = {"P": ORANGE, "E": BLUE, "T": VIOLET}
    for x in sec["selection_A"]:
        c0, r0, c1, r1 = secs[x["id"]]["emprise_px"]
        d.rectangle([c0 - 10, r0 - 10, c1 + 10, r1 + 10], outline="white", width=22)      # white halo: readable on the orange dumps
        d.rectangle([c0 - 4, r0 - 4, c1 + 4, r1 + 4], outline=colmap[x["situation"]], width=12)
        d.text((c1 + 10, r0 - 20), str(x["rang"]), fill="white", font_size=80, stroke_width=6, stroke_fill="#172126")
    im.crop(box).convert("RGB").resize(((box[2] - box[0]) // 2, (box[3] - box[1]) // 2)).save(tmp / "map-secteurs.png")

    # ---------------------------------------------------------------- story
    st = []
    st.append(Spacer(1, 3.2 * cm))
    st.append(P("Suivi des travaux miniers à Benguerir", "title"))
    st.append(P(f"Rapport détaillé : surfaces exploitées, verses et secteurs à reconnaître, étés {years[0]}–{years[-1]}, "
                "d’après les images Sentinel‑2 classées par apprentissage automatique", "subtitle"))
    st.append(table([["Nature", "Projet étudiant sur données publiques, sans accès aux données de l’exploitant. Cartes provisoires, non validées sur le terrain."],
                     ["Date", date.today().strftime("%d/%m/%Y")],
                     ["Calcul des surfaces", f"{r['run_id']} (amendement {pub['amendement'] if pub else '—'})"],
                     ["Calcul des secteurs", f"{sec['calcul']} (protocole {sec['protocole']})"],
                     ["Dépôt", f"nasa-in-mining, branche {git('branch', '--show-current')}, commit {head} (local)"]],
                    [4 * cm, 13 * cm], header=False, zebra=False))
    st.append(Spacer(1, 1 * cm))
    st.append(P("Toutes les valeurs de ce rapport sont lues dans les fichiers publiés du dépôt par le script "
                "<i>scripts/build_rapport_suivi_pdf.py</i> ; seules les descriptions de méthode sont rédigées.", "small"))
    st.append(NextPageTemplate("page"))
    st.append(PageBreak())
    st.append(Paragraph("Sommaire", ParagraphStyle("tt", parent=S["h1"])))
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"]]
    st.append(toc)
    st.append(PageBreak())

    # 1. synthesis
    st.append(P("1. Synthèse", "h1"))
    st.append(P(f"De {first_cum['annee']} à {years[-2]}, la surface exploitée cumulée de la mine de Benguerir passe de "
                f"<b>{fr(first_cum['exploitee_cumulee_ha'] / 100, 2)} km²</b> à <b>{fr(last_cum / 100, 2)} km²</b> "
                f"(+{fr(last_cum - first_cum['exploitee_cumulee_ha'])} ha). Les verses (stériles en cordons et verses) couvrent "
                f"<b>{fr(last['residus_ha'] / 100, 2)} km²</b> en {years[-1]}, soit {pct(last['residus_ha'] / last_cum)} de l’empreinte exploitée."))
    st.append(table([["Indicateur", "Valeur", "Lecture"],
                     [f"Surface exploitée cumulée, {years[-1]}", f"{fr(last_cum / 100, 2)} km²", f"Ouvertures confirmées jusqu’en {years[-2]}"],
                     [f"Verses, {years[-1]}", f"{fr(last['residus_ha'] / 100, 2)} km²", "Oscille selon l’été (erreurs de classement, 2022 observé à 89 %)"],
                     [f"Ouverture moyenne {opened[0]['annee']}–{opened[-1]['annee']}", f"{fr(rate)} ha/an", f"Tirée par {opened[0]['annee']} et {opened[1]['annee']}"],
                     [f"Ouverture moyenne {recent[0]['annee']}–{recent[-1]['annee']}", f"{fr(rate_recent)} ha/an", "Série d’un seul catalogue d’images"],
                     [f"Détecté en {years[-1]}, à confirmer", f"{fr(r['a_confirmer']['surface_ha'])} ha", f"Confirmé ou non avec l’été {years[-1] + 1}"],
                     ["Cohérence du modèle (validation croisée)", pct(r["validation"]["exactitude_globale"]), "Sur les étiquettes de l’agent, pas sur le terrain"]],
                    [6 * cm, 3 * cm, 8 * cm]))
    st.append(Spacer(1, 6))
    st.append(P("Ce qu’il faut retenir", "h2"))
    st += bullets([
        f"La mine s’étend d’environ {fr(rate_recent)} ha par an sur la période la plus homogène ({recent[0]['annee']}–{recent[-1]['annee']}).",
        f"Les ouvertures de {opened[0]['annee']} et {opened[1]['annee']} ({fr(opened[0]['nouvelle_exploitee_ha'])} et {fr(opened[1]['nouvelle_exploitee_ha'])} ha) restent "
        "environ quatre fois supérieures à la moyenne récente : expansion réelle ou reste de biais lié au changement de catalogue d’images.",
        "Pour une campagne de reconnaissance de cinq secteurs, la méthode proposée couvre les trois situations recherchées "
        f"(contre {cmp_['B']['situations_couvertes']} pour le choix des plus grandes verses), au prix de "
        f"{fr(cmp_['B']['verses_dernier_ete_ha'] - cmp_['A']['verses_dernier_ete_ha'])} ha de verses représentées en moins.",
        "Rien ici ne mesure de volume, de tonnage, de composition des matériaux ni de stabilité géotechnique.",
    ])
    st.append(P("<b>Avertissement.</b> Le modèle apprend sur des rectangles d’étiquettes tracés par l’agent de programmation, "
                "qu’aucune personne n’a encore relus. Aucune donnée terrain ni donnée de l’exploitant n’a été utilisée. Une partie de la série "
                "(2015–2017) est publiée par une décision prise après avoir vu un contrôle en échec ; elle est signalée comme telle.", "box"))
    st.append(PageBreak())

    # 2. context
    st.append(P("2. Contexte et périmètre", "h1"))
    st.append(P("L’étude porte sur la seule mine de phosphate de Benguerir (Maroc). Elle répond à une question de planification à long terme : "
                "quelle surface a été ouverte à l’exploitation, et quelle surface les verses occupent‑elles, été après été ? "
                "L’outil s’adresse à des ingénieurs de planification et à des lecteurs de portfolio ; il est conçu pour ordinateur, en français."))
    st.append(P("Périmètre", "h2"))
    st += bullets([
        f"Domaine de comptage : polygones miniers de Maus et al. (2022) élargis de 1,5 km, soit {fr(r['domaine_ha'] / 100, 1)} km².",
        f"Grille : {r['grille']['pas_m']} m, EPSG:32629, {r['grille']['forme'][1]} × {r['grille']['forme'][0]} pixels.",
        f"Période : étés {years[0]}–{years[-1]} ; analyse principale homogène sur 2018–{years[-1]} (un seul catalogue d’images).",
        "Données : uniquement publiques (Copernicus Sentinel‑2 ; polygones miniers publiés). Aucune prise de contact ni confirmation de l’exploitant.",
    ])
    st.append(P("Pourquoi l’optique plutôt que le radar", "h2"))
    st.append(P("À 10 m, les bandes optiques distinguent la nature des surfaces (cordons de stériles, fonds clairs, installations), et les étés de "
                "Benguerir sont presque sans nuages. La rétrodiffusion radar disponible (30 m) mêle rugosité et humidité et ne permet pas de tracer "
                "des étiquettes fiables. Les études radar (NISAR, OPERA) restent dans l’application comme travaux séparés."))

    # 3. data
    st.append(P("3. Données", "h1"))
    st.append(P("Chaque été est un composite de trois scènes Sentinel‑2 L2A de la tuile 29SPR. Les scènes 2018–2025 viennent du catalogue Earth Search ; "
                "celles de 2015–2017, absentes de ce catalogue, viennent de Microsoft Planetary Computer et reçoivent une correction radiométrique (section 6)."))
    rows = [["Été", "Dates des scènes", "Catalogue", "Domaine observé"]]
    for x in surf:
        sc = r["scenes_par_annee"][str(x["annee"])]
        rows.append([str(x["annee"]), ", ".join(s["date"][5:].replace("-", "/") for s in sc), "Planetary Computer" if sc[0]["catalogue"] != "earth-search" else "Earth Search",
                     pct(x["domaine_observe_ha"] / r["domaine_ha"])])
    st.append(table(rows, [1.6 * cm, 6.4 * cm, 4.4 * cm, 3 * cm]))
    st.append(P("Un pixel est « observé » s’il est clair (classe de scène végétation, sol nu ou eau) sur au moins deux des trois dates. "
                "Un pixel non observé n’est jamais compté comme absence de changement.", "small"))
    st.append(PageBreak())

    # 4. method
    st.append(P("4. Méthode", "h1"))
    st.append(P("4.1 Classement par forêt aléatoire", "h2"))
    st.append(P("Pour chaque pixel et chaque été, 16 variables sont calculées sur le composite : six bandes (bleu, vert, rouge, proche infrarouge, "
                "deux infrarouges à ondes courtes), cinq indices (NDVI, rapports SWIR/PIR, SWIR22/SWIR16, rouge/bleu, brillance), la texture locale "
                "(écart‑type sur 30 et 90 m, moyenne sur 90 m, gradient) et l’instabilité de la brillance entre les trois dates. Une forêt aléatoire de "
                "300 arbres (feuilles d’au moins 2 pixels, classes équilibrées, graine 20261128) attribue l’une des quatre classes, puis un filtre "
                "majoritaire 3 × 3 retire les pixels isolés."))
    imp = sorted(r["importance_variables"].items(), key=lambda kv: -kv[1])[:6]
    st.append(P("Variables les plus utilisées par le modèle : " + ", ".join(f"{k} ({pct(v)})" for k, v in imp) + ".", "small"))
    st.append(P("4.2 Étiquettes d’apprentissage", "h2"))
    from collections import Counter
    cnt = Counter((x["annee"], x["classe"]) for x in labels["rectangles"])
    ys_l = sorted({x["annee"] for x in labels["rectangles"]})
    rows = [["Été"] + [r["classes"][str(k)] for k in (1, 2, 3, 4)] + ["Total"]]
    for y in ys_l:
        rows.append([str(y)] + [str(cnt.get((y, k), 0)) for k in (1, 2, 3, 4)] + [str(sum(cnt.get((y, k), 0) for k in (1, 2, 3, 4)))])
    st.append(table(rows, [1.6 * cm, 3.0 * cm, 3.6 * cm, 3.8 * cm, 3.2 * cm, 1.6 * cm]))
    st.append(P(f"{len(labels['rectangles'])} rectangles (version {labels['version']}) tracés par photo‑interprétation des composites, non relus par une personne. "
                "Les rectangles d’un même lieu forment un seul groupe de validation ; ceux de 2018 sont aussi échantillonnés sur les images de l’autre catalogue.", "small"))
    st.append(P("4.3 Fiabilité", "h2"))
    v = r["validation"]
    st.append(P(f"Validation croisée en 5 plis où chaque lieu reste entier : {pct(v['exactitude_globale'])} des {fr(v['pixels'])} pixels étiquetés sont retrouvés. "
                "C’est une cohérence avec les étiquettes, pas une exactitude terrain."))
    rows = [["Classe", "Rectangles", "Précision", "Rappel", "F1"]]
    for k, c in v["par_classe"].items():
        rows.append([c["nom"], str(c["rectangles"]), pct(c["precision"]), pct(c["rappel"]), fr(c["f1"], 2)])
    st.append(table(rows, [7.5 * cm, 2.2 * cm, 2.4 * cm, 2.4 * cm, 2 * cm]))
    cm_ = v["matrice_confusion"]["lignes_reference_colonnes_prediction"]
    names = ["Hors", "Lisse", "Verses", "Install."]
    rows = [["Référence ↓ / prédiction →"] + names] + [[names[i]] + [fr(x) for x in row] for i, row in enumerate(cm_)]
    st.append(table(rows, [4.5 * cm, 3 * cm, 3 * cm, 3 * cm, 3 * cm]))
    st.append(P("Matrice de confusion (pixels). Les installations sont souvent confondues avec le sol hors exploitation, et la surface lisse avec les verses.", "small"))
    if r["validation"].get("par_origine"):
        po = r["validation"]["par_origine"]
        st.append(P(f"Par origine des exemples : série 2018–2025 {pct(po['serie']['exactitude'])}, étés 2015–2017 {pct(po['ancien']['exactitude'])}, "
                    f"copies de 2018 dans l’autre catalogue {pct(po['raccord']['exactitude'])}.", "small"))
    st.append(P("4.4 Indicateurs et règles de comptage", "h2"))
    st += bullets([
        "<b>Verses (résidus)</b> : pixels observés de la classe 3 l’été considéré.",
        "<b>Empreinte exploitée cumulée</b> : pixels entrés dans l’empreinte, un pixel y entrant l’été où il devient minier (classes 2 ou 3) "
        "<i>et</i> le reste l’été observé suivant. Les erreurs isolées d’un seul été n’y entrent donc pas.",
        "<b>Ouverture confirmée</b> : accroissement annuel de l’empreinte ; celle du dernier été reste « à confirmer ».",
        "<b>Cartes d’évolution</b> : année d’ouverture, année d’apparition des verses, changements entre deux étés (ouverture, mise en résidus, "
        "nivellement, retour, installations nouvelles), dérivés des cartes annuelles sans nouvel apprentissage ; le script vérifie l’égalité avec les surfaces publiées.",
    ])
    st.append(PageBreak())

    # 5. results
    st.append(P("5. Résultats 2015–2025", "h1"))
    st.append(img(tmp / "chart-cumul.png", 16.5 * cm, f"Figure 1 — Empreinte exploitée cumulée (ligne) et ouvertures confirmées par été (barres). "
                  f"Le dernier été ({years[-1]}) n’a pas encore de confirmation."))
    rows = [["Été", "Verses", "Surface lisse", "Installations", "Exploitée cumulée", "Ouverture confirmée", "Observé"]]
    for x in surf:
        rows.append([str(x["annee"]), fr(x["residus_ha"]), "non publié" if x["annee"] in masked else fr(x["remaniee_lisse_ha"]), fr(x["classe_4_ha"]),
                     fr(x["exploitee_cumulee_ha"]), fr(x["nouvelle_exploitee_ha"]) if x["nouvelle_exploitee_ha"] is not None else
                     (f"à confirmer ({fr(r['a_confirmer']['surface_ha'])})" if x is last else "—"), pct(x["domaine_observe_ha"] / r["domaine_ha"])])
    st.append(table(rows, [1.4 * cm, 2.1 * cm, 2.4 * cm, 2.4 * cm, 3 * cm, 3.4 * cm, 1.9 * cm]))
    st.append(P("Surfaces en hectares dans le domaine de comptage. La surface lisse 2015–2017 n’est pas publiée (section 6).", "small"))
    st.append(img(tmp / "chart-types.png", 16.5 * cm, "Figure 2 — Surfaces par type chaque été (km²). Les creux de 2020 et 2022 viennent surtout d’erreurs de classement "
                  "et, en 2022, d’une observation partielle."))
    st.append(img(tmp / "chart-changes.png", 16.5 * cm, "Figure 3 — Changements entre deux étés consécutifs (ha, pixels observés aux deux dates). "
                  "Mise en résidus et nivellement ne sont pas publiés pour les transitions touchant 2015–2017."))
    rows = [["Intervalle", "Ouverture", "Mise en résidus", "Nivellement", "Retour hors exploitation", "Installations nouvelles"]]
    for t in tr:
        rows.append([f"{t['de']} → {t['a']}"] + ["non publié" if t[f"t{k}_ha"] is None else fr(t[f"t{k}_ha"]) for k in range(1, 6)])
    st.append(table(rows, [2.6 * cm, 2.4 * cm, 2.8 * cm, 2.4 * cm, 3.6 * cm, 3.2 * cm]))
    st.append(P("« Ouverture » compte aussi la réouverture de secteurs déjà exploités ; « retour » et « installations nouvelles » sont les plus exposés "
                "aux erreurs de classement.", "small"))
    st.append(PageBreak())
    st.append(KeepTogether([P("Cartes", "h2"), Table([[RLImage(str(compact(tmp / "map-ouverture.png")), width=8.1 * cm, height=8.1 * cm * Image.open(tmp / "map-ouverture.png").size[1] / Image.open(tmp / "map-ouverture.png").size[0]),
                                                    RLImage(str(compact(tmp / "map-classes.png")), width=8.1 * cm, height=8.1 * cm * Image.open(tmp / "map-classes.png").size[1] / Image.open(tmp / "map-classes.png").size[0])]],
                                                  colWidths=[8.4 * cm, 8.4 * cm]),
                            P(f"Figure 4 — À gauche, année d’ouverture de chaque secteur (gris : déjà exploité en {first_cum['annee']} ; bleus de plus en plus foncés : "
                              f"ouvertures récentes). À droite, classes de l’été {years[-1]} (orange : verses ; vert : surface lisse ; violet : installations). "
                              f"Fond : composite Sentinel‑2 de {years[-1]} ; zone grisée hors du domaine.", "caption")]))

    # 6. corrections
    st.append(P("6. Changement de catalogue et corrections", "h1"))
    st.append(P("Les étés 2015–2017 proviennent d’un autre catalogue (traitement Sen2Cor 02.12). Un premier calcul les classait avec le modèle de 2018–2025 : "
                "les ouvertures 2016 et 2017 ressortaient à 744 et 777 ha, surtout parce que d’anciens cordons déjà présents en 2015 n’y étaient pas reconnus. "
                "Trois corrections ont été tentées, chacune fixée à l’avance dans un amendement avec ses critères de publication."))
    h = r.get("harmonisation") or {}
    if h:
        bands = {"blue": "Bleu", "green": "Vert", "red": "Rouge", "nir": "Proche infrarouge", "swir16": "SWIR 1,6 µm", "swir22": "SWIR 2,2 µm"}
        rows = [["Bande", "Gain", "Décalage"]] + [[bands.get(k, k), fr(x["gain"], 3), fr(x["decalage"], 4)] for k, x in h.items()]
        st.append(table(rows, [5 * cm, 3 * cm, 3 * cm]))
        st.append(P("Correction appliquée aux scènes de l’autre catalogue (réflectance corrigée = gain × réflectance + décalage), estimée sur les trois dates de 2018 "
                    "présentes dans les deux catalogues, par appariement des percentiles 1 à 99.", "small"))
    rows = [["Été de contrôle", "Résidus", "Empreinte de l’année", "Surface lisse", "Pixels identiques"]]
    for y in ("2018", "2019"):
        b = r.get(f"raccord_{y}")
        if b:
            rows.append([f"{y}" + (" (estimation)" if y == "2018" else " (contrôle indépendant)"), pct(b["residus_ha"]["ecart_relatif"], 1),
                         pct(b["exploitee_annee_ha"]["ecart_relatif"], 1), pct(b["lisse_ha"]["ecart_relatif"], 1), pct(b["accord_pixels"])])
    st.append(table(rows, [5 * cm, 2.6 * cm, 3.4 * cm, 2.8 * cm, 3 * cm]))
    st.append(P("Écart entre les deux catalogues à dates égales (autre catalogue corrigé − série publiée), hors des lieux d’apprentissage. "
                "Limites fixées avant le calcul : ±10 % (résidus), ±5 % (empreinte), ±20 % (surface lisse).", "small"))
    st.append(table([["Tentative", "Empreinte", "Surface lisse", "Zones de contrôle reconnues", "Publié"],
                     ["Modèle d’origine (raccord 2018)", "−9,4 %", "−71 %", "0 %", "Repli seulement"],
                     ["+ exemples 2015–2017 (1.0.4)", "−5,3 %", "−43 %", "52 %", "Non"],
                     ["+ correction des catalogues (1.0.5, contrôle 2019)", "+2,7 %", "+24,7 %", "53 %", "Par décision a posteriori (1.0.6)"]],
                    [6.2 * cm, 2.2 * cm, 2.4 * cm, 3.4 * cm, 3.2 * cm]))
    if pub:
        st.append(P(f"<b>Décision de publication (amendement {pub['amendement']}).</b> {pub['nature']} {pub['raison']} Masqué : surface remaniée lisse des étés "
                    f"{', '.join(map(str, pub['masque']['annees']))}, et mise en résidus et nivellement des transitions qui les touchent.", "box"))
    st.append(P("Journal des amendements", "h2"))
    rows = [["Version", "Objet"]]
    for vname, a in amend.items():
        rows.append([vname, a.get("objet") or "Classe 2 renommée « surface remaniée claire et lisse » (fond de fosse, front, aire nivelée), avant toute étiquette."])
    st.append(table(rows, [1.8 * cm, 15.2 * cm]))
    st.append(PageBreak())

    # 7. sectors
    st.append(P("7. Secteurs à reconnaître", "h1"))
    st.append(P("Scénario étudiant : un budget hypothétique permet d’examiner cinq secteurs de 500 m lors d’une campagne de reconnaissance des verses. "
                "On cherche à documenter à la fois des dépôts anciens persistants (P), des extensions récentes (E) et des transitions difficiles à "
                f"interpréter (T). Les règles (protocole {sec['protocole']}) ont été gelées avant le premier classement, la série ayant déjà été explorée : "
                "il s’agit d’un essai rétrospectif."))
    st += bullets([
        "<b>P</b> : au moins 5 ha de pixels classés verses en 2018 et lors d’au moins 80 % des étés observés suivants.",
        "<b>E</b> : au moins 2 ha de pixels devenus verses en 2023 ou 2024, encore verses en 2025, et observés hors verses au moins deux étés avant.",
        "<b>T</b> : au moins 2 ha (et 10 % du secteur) de pixels qui passent au moins trois fois entre verses et une autre classe.",
        "<b>Sélection A</b> : tours P, E, T, P, E ; à chaque tour le meilleur secteur non contigu aux choisis. <b>B</b> : les cinq plus grandes verses en 2025. "
        "<b>C</b> : 10 000 tirages au hasard (graine 20261128).",
    ])
    n_el = sum(s["eligible"] for s in sec["secteurs"])
    st.append(P(f"Sur les mailles qui touchent le domaine, {n_el} sont admissibles ; "
                f"{sec['sensibilite'][0]['situations_disponibles']['P']} relèvent de P, {sec['sensibilite'][0]['situations_disponibles']['E']} de E et "
                f"{sec['sensibilite'][0]['situations_disponibles']['T']} de T.", "small"))
    st.append(img(tmp / "map-secteurs.png", 9.5 * cm, "Figure 5 — Les cinq secteurs retenus (orange : P ; bleu : E ; violet : T), numérotés par rang, sur les classes de 2025."))
    rows = [["Rang", "Secteur", "Situation", "Justification (valeurs du calcul)"]]
    for x in sec["selection_A"]:
        s = secs[x["id"]]
        rows.append([str(x["rang"]), s["id"], s["situation_libelle"], s["justification"]])
    st.append(table(rows, [1.1 * cm, 2.9 * cm, 3.3 * cm, 9.7 * cm]))
    st.append(P("Questions à vérifier sur le terrain", "h2"))
    for x in sec["selection_A"]:
        s = secs[x["id"]]
        st.append(P(f"<b>{s['id']}</b> — {s['question']}" + (f" <i>Indices contradictoires : {' '.join(s['desaccords'])}</i>" if s.get("desaccords") else ""), "bullet"))
    st.append(P("Comparaison des méthodes", "h2"))
    st.append(img(tmp / "chart-methods.png", 16.5 * cm, "Figure 6 — Même ensemble admissible, même budget de cinq secteurs. Pour le hasard : médiane et quartiles."))
    rows = [["Méthode", "Situations (sur 3)", "Paires contiguës", "Verses 2025 (ha)", "P (ha)", "E (ha)", "T (ha)"]]
    for k, label in (("A", "A — proposée"), ("B", "B — plus grande surface")):
        m = cmp_[k]
        rows.append([label, str(m["situations_couvertes"]), str(m["paires_contigues"]), fr(m["verses_dernier_ete_ha"]), fr(m["score_P_ha"]), fr(m["score_E_ha"], 1), fr(m["score_T_ha"])])
    c = cmp_["C"]
    rows.append(["C — hasard (médiane)", fr(c["situations_couvertes"]["mediane"]), fr(c["paires_contigues"]["mediane"]), fr(c["verses_dernier_ete_ha"]["mediane"]),
                 fr(c["score_P_ha"]["mediane"]), fr(c["score_E_ha"]["mediane"], 1), fr(c["score_T_ha"]["mediane"])])
    st.append(table(rows, [4.2 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm]))
    st.append(P(f"Au hasard, {pct(c['part_trois_situations'])} des tirages couvrent les trois situations. Si la campagne ne vise que les grands dépôts anciens, "
                "la méthode B suffit et représente davantage d’hectares.", "small"))
    sens_head = P("Sensibilité", "h2")
    rows = [["Variante", "Admissibles", "A : situations · contiguës · verses", "B : situations · contiguës · verses", "Hasard : 3 situations"]]
    for vv in sec["sensibilite"]:
        rows.append([vv["maille"], str(vv["admissibles"]), f"{vv['A']['situations_couvertes']} · {vv['A']['paires_contigues']} · {fr(vv['A']['verses_dernier_ete_ha'])} ha",
                     f"{vv['B']['situations_couvertes']} · {vv['B']['paires_contigues']} · {fr(vv['B']['verses_dernier_ete_ha'])} ha", pct(vv["C"]["part_trois_situations"])])
    st.append(KeepTogether([sens_head, table(rows, [4.4 * cm, 2 * cm, 4 * cm, 4 * cm, 2.6 * cm])]))
    rt = sec["test_retrospectif"]
    st.append(P("Test rétrospectif (coupure 2024)", "h2"))
    st.append(P(f"Indicateurs recalculés avec les seuls étés 2018–{rt['coupure']}. La sélection A retient alors {len(rt['A'])} secteurs"
                f"{' (' + rt['A_raison'] + ')' if rt['A_raison'] else ''} et couvre {rt['metriques_A']['situations_couvertes']} situations ; B en couvre "
                f"{rt['metriques_B']['situations_couvertes']} avec {rt['metriques_B']['paires_contigues']} paires contiguës. La sélection ne change pas si la carte de 2025 "
                "est remplacée par du bruit."))
    rows = [["Secteur", "Situation", f"Verses {rt['coupure']} → {rt['coupure'] + 1}", "Encore verses", "Extension encore verses", "Alternance qui change encore"]]
    for o in rt["A"]:
        rows.append([o["id"], {"P": "Persistant", "E": "Extension", "T": "Transition"}.get(o["situation"], "—"), f"{fr(o['verses_2024_ha'], 1)} → {fr(o['verses_2025_ha'], 1)} ha",
                     pct(o["part_verses_2024_encore_verses_2025"]), pct(o["part_extension_encore_verses_2025"]), pct(o["part_alternance_qui_change_encore_2024_2025"])])
    st.append(table(rows, [3 * cm, 2.4 * cm, 3.4 * cm, 2.4 * cm, 2.9 * cm, 2.9 * cm]))
    st.append(P(rt["limite"], "small"))
    crops = sorted((SECT / "test-retrospectif").glob("*.png"))
    for o in rt["A"][:2]:
        f = SECT / "test-retrospectif" / f"coupure2024-{o['id']}.png"
        if f.exists():
            st.append(img(f, 16.5 * cm, f"Secteur {o['id']} : composites 2024 et 2025 au même cadrage (couleurs naturelles puis classes) ; cadre cyan = la maille."))
    st.append(PageBreak())

    # 8. app
    st.append(P("8. L’outil", "h1"))
    st.append(P("L’application s’ouvre sur « Suivi des travaux miniers à Benguerir ». Cinq onglets, utilisables à la souris et au clavier ; l’adresse garde "
                "l’onglet, la carte, l’été et le secteur affichés, de sorte qu’un lien copié rouvre la même vue."))
    st.append(table([["Onglet", "Contenu"],
                     ["Vue générale", "Quatre indicateurs, carte d’avancement, empreinte cumulée et ouvertures annuelles"],
                     ["Cartes d’évolution", "État du site, changements de l’année, année d’ouverture, année des résidus, comparaison au rideau ; frise des étés"],
                     ["Courbes de suivi", "Cinq courbes avec note de lecture"],
                     ["Secteurs à reconnaître", "Carte des cinq secteurs, fiches (deux vues datées, question de terrain), comparaison des méthodes, exports"],
                     ["Données et méthode", "Tableaux, fiabilité, raccord des catalogues, décision de publication, fichiers SIG"]], [4 * cm, 13 * cm]))
    caps = [(HIST / "20261128T194500Z-publication-2015-2017/captures/vue-generale.png", "Figure 7 — Vue générale."),
            (HIST / "20261128T200000Z-secteurs-a-reconnaitre/captures/fiche-S500-L19-C17.png", "Figure 8 — Onglet « Secteurs à reconnaître », fiche du secteur S500-L19-C17.")]
    for path, cap in caps:
        if path.exists():
            im = Image.open(path)
            im.crop((0, 0, im.width, min(im.height, int(im.width * 1.35)))).convert("RGB").save(tmp / path.name)
            st.append(img(tmp / path.name, 13.5 * cm, cap))

    # 9. verification
    st.append(P("9. Vérifications", "h1"))
    st += bullets([
        "Chaque calcul porte un manifeste (empreintes SHA‑256 des entrées, du code et des sorties) et refuse de publier si le code n’est pas commité.",
        "Les cartes d’évolution sont recalculées et vérifiées contre les surfaces publiées (ouvertures, empreinte initiale, surface à confirmer).",
        "La grille des secteurs redonne exactement la surface du raster, du domaine, des pixels observés et des verses de chaque été.",
        "Le classement des secteurs est reproductible ; la sélection rétrospective ne dépend pas de 2025.",
        "Tests automatisés au moment de la livraison : 18 tests Python, 46 tests unitaires de l’interface, 28 parcours dans un navigateur (souris, clavier, accessibilité), build.",
    ])

    # 10. limits
    st.append(P("10. Limites et prochaines étapes", "h1"))
    st += bullets([
        "Étiquettes d’apprentissage tracées par l’agent, non relues ; classes « surface lisse » et « installations » peu fiables.",
        "Surfaces non corrigées des erreurs de classement : aucun échantillon de référence indépendant.",
        "Ouvertures 2016–2017 nettement au‑dessus de la moyenne récente ; publication 2015–2017 par décision a posteriori.",
        "Hors de portée : volumes, tonnages, composition des matériaux, stabilité géotechnique, réhabilitation ; aucune validation terrain.",
        "Le test rétrospectif des secteurs n’est pas une prévision indépendante ; la relecture humaine à l’aveugle reste à faire.",
    ])
    st.append(P("Prochaines étapes, dans l’ordre", "h2"))
    for i, t in enumerate(["Relire en équipe les étiquettes d’apprentissage, puis relancer les calculs.",
                           "Constituer un échantillon de référence indépendant pour corriger les surfaces.",
                           "Faire remplir la feuille de relecture à l’aveugle des secteurs.",
                           "Vérifier les ouvertures 2016–2017 sur une image d’archive très haute résolution.",
                           f"Confirmer les {fr(r['a_confirmer']['surface_ha'])} ha détectés en {years[-1]} avec l’été {years[-1] + 1}."], 1):
        st.append(Paragraph(t, S["bullet"], bulletText=f"{i}."))

    # annex
    st.append(P("Annexe — fichiers sources", "h1"))
    st += bullets([
        "cases/benguerir-suivi-surfaces/output/ : classes annuelles (GeoTIFF), resume.json, surfaces.csv, publication.json, evolution/",
        "cases/benguerir-suivi-surfaces/ : protocole.json, amendements 1.0.1 à 1.0.6, etiquettes.json, scenes-anciennes.json",
        "cases/benguerir-secteurs-reconnaissance/ : protocole.json, output/secteurs.json, secteurs.csv, secteurs.geojson, relecture-aveugle.csv",
        "docs/agent-history/ : rapports de passation de chaque étape (méthode, commandes, contrôles, limites)",
        "Images : Copernicus Sentinel‑2 L2A via Earth Search et Microsoft Planetary Computer ; domaine minier d’après Maus et al. (2022).",
    ])

    DEST.parent.mkdir(parents=True, exist_ok=True)
    doc = Doc(DEST)
    doc.multiBuild(st)
    print(DEST)


if __name__ == "__main__":
    main()
