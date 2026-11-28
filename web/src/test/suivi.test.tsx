import { fireEvent, render, screen, within } from "@testing-library/react";
import { autreCatalogue, fondUrl, isEvolution, isSummary, SuiviSurfaces, type Evolution, type Summary } from "../suivi/SuiviSurfaces";
import { linearTrend, movingAverage } from "../suivi/charts";

const year = (annee: number, residus: number, cumul: number, nouvelle: number | null, observe = 5000) => ({
  annee, domaine_observe_ha: observe, residus_ha: residus, remaniee_lisse_ha: 300, classe_4_ha: 120, exploitee_cumulee_ha: cumul, nouvelle_exploitee_ha: nouvelle,
});
const summary: Summary = {
  run_id: "RUN-TEST", nature: "test", etiquettes_version: "agent-2", calcul_optique: "S2-TEST", annees: [2018, 2019, 2020], domaine_ha: 5000,
  surfaces: [year(2018, 1000, 1500, null), year(2019, 1100, 1650, 150, 3800), year(2020, 1250, 1800, 150)],
  validation: { exactitude_globale: 0.9, pixels: 1234, portee: "Portée de test.", par_classe: { "3": { nom: "Résidus", pixels: 10, rectangles: 3, precision: 0.9, rappel: 0.8, f1: 0.85 } },
    matrice_confusion: { ordre: [1, 2, 3, 4], lignes_reference_colonnes_prediction: [] } },
  importance_variables: {},
};
const tr = (de: number, a: number) => ({ de, a, observe_deux_etes_ha: 5000, t1_ha: 200, t2_ha: 90, t3_ha: 40, t4_ha: 10, t5_ha: 30, ouverture_annee_ha: 150 });
const evolution: Evolution = {
  annees: [2018, 2019, 2020], couleurs_annees: ["#888", "#ccf", "#00f"], deja_exploite_ha: 1500, transitions: [tr(2018, 2019), tr(2019, 2020)],
  changements: { "1": { nom: "Ouverture", couleur: "#2a78d6" }, "2": { nom: "Mise en résidus", couleur: "#eb6834" }, "3": { nom: "Nivellement ou décapage", couleur: "#1baf7a" },
    "4": { nom: "Retour", couleur: "#777" }, "5": { nom: "Installations nouvelles", couleur: "#6250d6" } },
};

function mockApi(status = 200, s: Summary = summary, e: Evolution = evolution, pub: unknown = null) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
    if (status !== 200) return new Response("{}", { status });
    if (String(url).includes("publication")) return pub ? new Response(JSON.stringify(pub), { status: 200 }) : new Response("", { status: 404 });
    return new Response(JSON.stringify(String(url).includes("evolution") ? e : s), { status: 200 });
  });
}

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.restoreAllMocks());

describe("outil de suivi des travaux", () => {
  it("reconnaît les fichiers publiés et refuse un format inattendu", () => {
    expect(isSummary(summary)).toBe(true);
    expect(isSummary({ ...summary, surfaces: [] })).toBe(false);
    expect(isEvolution(evolution)).toBe(true);
    expect(isEvolution({ annees: [] })).toBe(false);
  });

  it("vue générale : surfaces de la dernière année et rythme moyen d’ouverture", async () => {
    mockApi();
    render(<SuiviSurfaces />);
    expect(await screen.findByRole("tab", { name: "Vue générale" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Surface exploitée cumulée, été 2020").parentElement).toHaveTextContent("18,00 km²");
    expect(screen.getByText("Rythme moyen d’ouverture").parentElement).toHaveTextContent("150 ha/an");
    expect(screen.getByAltText("Année d’ouverture de chaque secteur exploité")).toHaveAttribute("src", "/api/suivi/evolution/annee-ouverture.png");
  });

  it("ouverture confirmée sur deux étés : le dernier été reste à confirmer et n’entre pas dans le rythme", async () => {
    const confirmed: Summary = { ...summary, regle_cumul: "deux étés", a_confirmer: { annee: 2020, surface_ha: 80 },
      surfaces: [year(2018, 1000, 1500, null), year(2019, 1100, 1650, 150), year(2020, 1250, 1650, null)] };
    const evo: Evolution = { ...evolution, a_confirmer_ha: 80, transitions: [tr(2018, 2019), { ...tr(2019, 2020), ouverture_annee_ha: null }] };
    mockApi(200, confirmed, evo);
    render(<SuiviSurfaces />);
    await screen.findByRole("tab", { name: "Vue générale" });
    expect(screen.getByText("Rythme moyen d’ouverture").parentElement).toHaveTextContent("150 ha/an");
    expect(screen.getByText("+ 80 ha détectés en 2020, à confirmer")).toBeInTheDocument();
    expect(screen.getByText(/Déjà exploité en 2018/).parentElement).not.toHaveTextContent("à confirmer");
    fireEvent.click(screen.getByRole("tab", { name: "Données et méthode" }));
    const table = screen.getByRole("table", { name: /Surfaces par été/ });
    expect(within(table).getByRole("row", { name: /^2020/ })).toHaveTextContent("à confirmer (80)");
    expect(screen.getByText(/à condition de l’être encore l’été observé suivant/)).toBeInTheDocument();
  });

  it("repli : étés indicatifs hors de l’empreinte cumulée, correction non publiée expliquée", async () => {
    const indicative = { ...year(2018, 1000, 0, null), exploitee_cumulee_ha: null };
    const fallback: Summary = { ...summary, regle_cumul: "deux étés", a_confirmer: { annee: 2020, surface_ha: 30 },
      scenes_par_annee: { "2018": [{ id: "x", date: "2018-07-12", catalogue: "planetary-computer" }] },
      repli: { apres_calcul: "RUN-CORRIGE", debut_cumul: 2019, definition: "Modèle 1.0.3, empreinte à partir de 2019.",
        calcul_corrige: { criteres: { raccord: false, tous: false }, raccord: { residus_ha: 0, exploitee_annee_ha: -0.053, lisse_ha: -0.43 },
          zones_controle: 0.52, validation_croisee: 0.786, ouvertures_ha: { "2018": null } } },
      surfaces: [indicative, year(2019, 1100, 1650, null), year(2020, 1250, 1650, null)] };
    const evo: Evolution = { ...evolution, debut_cumul: 2019, annees_ouverture: [2019, 2020], couleurs_annees: ["#888", "#00f"], deja_exploite_ha: 1650,
      a_confirmer_ha: 30, transitions: [{ ...tr(2018, 2019), ouverture_annee_ha: null }, { ...tr(2019, 2020), ouverture_annee_ha: null }] };
    window.history.replaceState(null, "", "/?vue=cartes&couche=ouverture");
    mockApi(200, fallback, evo);
    render(<SuiviSurfaces />);
    const side = await screen.findByRole("complementary", { name: "Légende et mesures" });
    expect(within(side).getByText("Déjà exploité en 2019").parentElement).toHaveTextContent(/1\s650 ha/);
    expect(within(side).queryByText(/2018/)).toBeNull();
    fireEvent.click(screen.getByRole("tab", { name: "Données et méthode" }));
    const table = screen.getByRole("table", { name: /Surfaces par été/ });
    expect(within(table).getByRole("row", { name: /^2018/ })).toHaveTextContent("hors cumul");
    expect(screen.getByRole("heading", { name: "Correction tentée, puis repli (amendement 1.0.4)" })).toBeInTheDocument();
    expect(screen.getByText(/RUN-CORRIGE/).parentElement).toHaveTextContent("−5,3 %");
    expect(screen.getByText(/sont des cartes indicatives/)).toBeInTheDocument();
  });

  it("correction des catalogues : gains publiés, raccord 2019 décisif et raccord 2018 d’estimation", async () => {
    const b = (es: number, pc: number) => ({ earth_search: es, planetary_computer: pc, ecart_relatif: pc / es - 1 });
    const bridge = (ok: boolean, lisse: [number, number]) => ({ scenes: ["s"], accord_pixels: 0.95, residus_ha: b(1000, 1004), exploitee_annee_ha: b(1400, 1438),
      lisse_ha: b(...lisse), critere: "|écart relatif| ≤ 20 % pour la surface lisse", satisfait: ok });
    const corrected: Summary = { ...summary, scenes_par_annee: { "2018": [{ id: "x", date: "2018-07-12", catalogue: "planetary-computer" }] },
      harmonisation: { blue: { gain: 1.1032, decalage: -0.0164 }, nir: { gain: 1.0491, decalage: -0.0123 } },
      raccord_2018: bridge(false, [477, 373]), raccord_2019: bridge(false, [378, 471]),
      criteres: { raccord: false, zones_controle: true, validation_croisee: true, tous: false, raccord_decisif: 2019 } };
    window.history.replaceState(null, "", "/?vue=donnees");
    mockApi(200, corrected);
    render(<SuiviSurfaces />);
    expect(await screen.findByText(/Correction appliquée \(amendement 1\.0\.5\)/)).toHaveTextContent("bleu ×1,103 −0,016");
    const ctl = screen.getByRole("table", { name: /Été 2019, mêmes dates, deux catalogues — contrôle indépendant/ });
    expect(within(ctl).getByRole("row", { name: /Surface remaniée lisse/ })).toHaveTextContent("+24,6 %");
    expect(screen.getByRole("table", { name: /Été 2018, mêmes dates, deux catalogues — année d’estimation/ })).toBeInTheDocument();
    expect(screen.getAllByText(/Critère fixé avant le calcul/)).toHaveLength(1);
    expect(screen.getByText(/Raccord des catalogues en 2019 \(contrôle indépendant/)).toHaveTextContent("non satisfait");
  });

  it("publication décidée après le contrôle : surface lisse et changements masqués, décision affichée", async () => {
    const pub = { run_id: "RUN-TEST", amendement: "1.0.6", nature: "Décision prise APRÈS avoir vu le résultat.", decideur: "Propriétaire", raison: "L’empreinte respecte sa limite.",
      masque: { annees: [2018], grandeurs: ["remaniee_lisse_ha"], types_de_changement: [2, 3], transitions: [2019] },
      avertissements: ["Les ouvertures de 2019 restent à vérifier."] };
    const evo: Evolution = { ...evolution, transitions: [{ ...tr(2018, 2019), t2_ha: null, t3_ha: null }, tr(2019, 2020)] };
    window.history.replaceState(null, "", "/?vue=cartes&couche=changements&annee=2019");
    mockApi(200, summary, evo, pub);
    render(<SuiviSurfaces />);
    const side = await screen.findByRole("complementary", { name: "Légende et mesures" });
    expect(within(side).getByRole("checkbox", { name: /Mise en résidus/ })).toBeDisabled();
    expect(within(side).getByText("Mise en résidus").parentElement).toHaveTextContent("non publié");
    expect(screen.queryByAltText(/Mise en résidus, été 2018 → 2019/)).toBeNull();
    expect(screen.getByAltText("Ouverture, été 2018 → 2019")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("radio", { name: /État du site/ }));
    fireEvent.keyDown(screen.getByRole("slider", { name: "Été affiché" }), { key: "Home" });
    expect(within(side).getByText("Surface remaniée lisse").parentElement).toHaveTextContent("non publié");
    expect(within(side).getByText(/Surface minière, type non publié/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Données et méthode" }));
    expect(within(screen.getByRole("table", { name: /Surfaces par été/ })).getByRole("row", { name: /^2018/ })).toHaveTextContent("non publié");
    expect(screen.getByText(/Publication décidée après le contrôle \(amendement 1\.0\.6\)/)).toBeInTheDocument();
    expect(screen.getByText("Les ouvertures de 2019 restent à vérifier.")).toBeInTheDocument();
  });

  it("onglets au clavier, état dans l’URL, et carte des changements de l’année", async () => {
    mockApi();
    render(<SuiviSurfaces />);
    const tab = await screen.findByRole("tab", { name: "Vue générale" });
    fireEvent.keyDown(tab, { key: "ArrowRight" });
    expect(screen.getByRole("tab", { name: "Cartes d’évolution" })).toHaveAttribute("aria-selected", "true");
    expect(window.location.search).toContain("vue=cartes");
    fireEvent.click(screen.getByRole("radio", { name: /Changements de l’année/ }));
    const side = screen.getByRole("complementary", { name: "Légende et mesures" });
    expect(within(side).getByRole("heading", { level: 2 })).toHaveTextContent("Été 2019 → 2020");
    expect(screen.getByAltText("Ouverture, été 2019 → 2020")).toHaveAttribute("src", "/api/suivi/evolution/changements-2020-1.png");
    expect(screen.queryByAltText(/Installations nouvelles/)).toBeNull();               // unreliable types are hidden by default
    fireEvent.click(within(side).getByRole("checkbox", { name: /Installations nouvelles/ }));
    expect(screen.getByAltText("Installations nouvelles, été 2019 → 2020")).toBeInTheDocument();
    expect(window.location.search).toBe("?vue=cartes&couche=changements&annee=2020");
  });

  it("comparaison de deux étés au rideau, avec l’écart des surfaces", async () => {
    window.history.replaceState(null, "", "/?vue=cartes&couche=comparer&annee=2020&avec=2018");
    mockApi();
    render(<SuiviSurfaces />);
    const side = await screen.findByRole("complementary", { name: "Légende et mesures" });
    expect(within(side).getByText("Résidus").parentElement).toHaveTextContent("+250 ha");
    expect(screen.getByAltText("Classes de l’été 2018 (à gauche du rideau)")).toBeInTheDocument();
    expect(screen.getByAltText("Classes de l’été 2020 (à droite du rideau)")).toBeInTheDocument();
  });

  it("été ajouté d’un autre catalogue : fond publié avec la classification, avertissement et raccord", async () => {
    const scene = (date: string, catalogue: string) => ({ id: "S-" + date, date, catalogue });
    const added: Summary = { ...summary, fonds: { "2018": "fond-ete-2018.png" },
      scenes_par_annee: { "2018": [scene("2018-07-12", "planetary-computer"), scene("2018-09-10", "planetary-computer")], "2019": [scene("2019-06-21", "earth-search")], "2020": [scene("2020-07-15", "earth-search")] },
      raccord_2018: { scenes: ["a"], accord_pixels: 0.93, residus_ha: { earth_search: 1000, planetary_computer: 1040, ecart_relatif: 0.04 },
        exploitee_annee_ha: { earth_search: 1400, planetary_computer: 1386, ecart_relatif: -0.01 }, critere: "|écart relatif| ≤ 10 %", satisfait: true,
        passage_ha: { ordre: [1, 2, 3, 4], lignes_earth_search_colonnes_planetary_computer: [[900, 0, 10, 5], [20, 100, 280, 0], [30, 0, 900, 10], [0, 0, 0, 50]] } } };
    expect(fondUrl(added, 2018)).toBe("/api/suivi/fond-ete-2018.png");
    expect(fondUrl(added, 2019)).toBe("/historique/optique/ete-2019.png");
    expect(autreCatalogue(added, 2018)).toBe(true);
    expect(autreCatalogue(added, 2019)).toBe(false);
    window.history.replaceState(null, "", "/?vue=cartes&couche=classes&annee=2018");
    mockApi(200, added);
    render(<SuiviSurfaces />);
    const side = await screen.findByRole("complementary", { name: "Légende et mesures" });
    expect(within(side).getByText(/images d’un autre catalogue/)).toBeInTheDocument();
    expect(screen.getByText("Composite Sentinel‑2 des 12 juil., 10 sept. (catalogue Planetary Computer)")).toBeInTheDocument();
    expect(screen.getByAltText("Composite Sentinel‑2 en couleurs naturelles, été 2018")).toHaveAttribute("src", "/api/suivi/fond-ete-2018.png");
    fireEvent.click(screen.getByRole("tab", { name: "Données et méthode" }));
    const bridge = screen.getByRole("table", { name: /Été 2018, mêmes dates, deux catalogues/ });
    expect(within(bridge).getByRole("row", { name: /^Résidus/ })).toHaveTextContent("+4 %");
    expect(screen.getByText(/Pixels classés de la même façon/)).toHaveTextContent("93 %");
    expect(screen.getByText(/Les étés 2018 n’ont pas d’étiquettes/)).toBeInTheDocument();
    expect(within(bridge).getByRole("row", { name: /Surface remaniée lisse/ })).toHaveTextContent("−75 %");
    expect(screen.getByText(/le modèle sous‑estime fortement la surface remaniée lisse/)).toBeInTheDocument();
  });

  it("explique un échec de chargement", async () => {
    mockApi(404);
    render(<SuiviSurfaces />);
    expect(await screen.findByRole("alert")).toHaveTextContent("HTTP 404");
  });

  it("tendance linéaire et moyenne glissante", () => {
    const t = linearTrend([2018, 2019, 2020], [10, 20, 30]);
    expect(t.slope).toBeCloseTo(10);
    expect(t.at(2021)).toBeCloseTo(40);
    expect(movingAverage([1, 2, 3, 4])).toEqual([1.5, 2, 3, 3.5]);
  });
});
