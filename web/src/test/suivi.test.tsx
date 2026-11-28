import { fireEvent, render, screen, within } from "@testing-library/react";
import { isEvolution, isSummary, SuiviSurfaces, type Evolution, type Summary } from "../suivi/SuiviSurfaces";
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

function mockApi(status = 200) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
    if (status !== 200) return new Response("{}", { status });
    return new Response(JSON.stringify(String(url).includes("evolution") ? evolution : summary), { status: 200 });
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
