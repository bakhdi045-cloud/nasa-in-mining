import { fireEvent, render, screen, within } from "@testing-library/react";
import { isSummary, SuiviSurfaces, type Summary } from "../suivi/SuiviSurfaces";

const year = (annee: number, residus: number, cumul: number, nouvelle: number | null, observe = 5000) => ({
  annee, domaine_observe_ha: observe, residus_ha: residus, remaniee_lisse_ha: 300, classe_4_ha: 120, exploitee_cumulee_ha: cumul, nouvelle_exploitee_ha: nouvelle,
});
const summary: Summary = {
  run_id: "RUN-TEST", nature: "test", etiquettes_version: "agent-1", calcul_optique: "S2-TEST", annees: [2018, 2019, 2020], domaine_ha: 5000,
  surfaces: [year(2018, 1000, 1500, null), year(2019, 1100, 1650, 150, 3800), year(2020, 1250, 1800, 150)],
  validation: { exactitude_globale: 0.9, pixels: 1234, portee: "Portée de test.", par_classe: { "3": { nom: "Résidus", pixels: 10, rectangles: 3, precision: 0.9, rappel: 0.8, f1: 0.85 } },
    matrice_confusion: { ordre: [1, 2, 3, 4], lignes_reference_colonnes_prediction: [] } },
  importance_variables: {},
};

beforeEach(() => window.history.replaceState(null, "", "/suivi"));
afterEach(() => vi.restoreAllMocks());

describe("suivi des surfaces", () => {
  it("reconnaît un résumé publié et refuse un format inattendu", () => {
    expect(isSummary(summary)).toBe(true);
    expect(isSummary({ ...summary, surfaces: [] })).toBe(false);
    expect(isSummary({ run_id: "x" })).toBe(false);
  });

  it("affiche la dernière année, puis la carte, les mesures et l’URL suivent la frise", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(summary), { status: 200 }));
    render(<SuiviSurfaces />);
    const measures = await screen.findByRole("complementary", { name: "Été 2020" });
    expect(within(measures).getByText("Surface de résidus").parentElement).toHaveTextContent("1 250");
    expect(screen.getByAltText("Classes calculées pour l’été 2020")).toHaveAttribute("src", "/api/suivi/classes-2020.png");
    fireEvent.keyDown(screen.getByRole("slider", { name: "Année affichée" }), { key: "ArrowLeft" });
    const m2019 = screen.getByRole("complementary", { name: "Été 2019" });
    expect(within(m2019).getByText("Surface exploitée cumulée depuis 2018").parentElement).toHaveTextContent("1 650");
    expect(within(m2019).getByText(/1 500 000 m² ouverts depuis l’été précédent/)).toBeInTheDocument();
    expect(screen.getByAltText("Composite Sentinel‑2 en couleurs naturelles, été 2019")).toHaveAttribute("src", "/historique/optique/ete-2019.png");
    expect(window.location.search).toBe("?annee=2019");
    expect(within(m2019).getByText(/sous‑estimées/)).toBeInTheDocument();      // 76 % of the domain observed
  });

  it("le premier été n’a pas d’accroissement, et la couche des classes peut être masquée", async () => {
    window.history.replaceState(null, "", "/suivi?annee=2018");
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(summary), { status: 200 }));
    render(<SuiviSurfaces />);
    expect(await screen.findByText("première année : pas d’accroissement mesurable")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("checkbox", { name: "Classes calculées" }));
    expect(screen.queryByAltText("Classes calculées pour l’été 2018")).toBeNull();
  });

  it("explique un échec de chargement", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 404 }));
    render(<SuiviSurfaces />);
    expect(await screen.findByRole("alert")).toHaveTextContent("HTTP 404");
  });
});
