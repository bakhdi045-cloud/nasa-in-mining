import { render, screen, within } from "@testing-library/react";
import { ResultsHub, type ResultEntry } from "../resultats/ResultsHub";

const entry = (over: Partial<ResultEntry>): ResultEntry => ({
  id: "x", rang: "base", titre: "Titre", periode: { debut: 2020, fin: 2021, libelle: "Étés 2020 et 2021" },
  donnees: "Sentinel‑1", question: "Question ?", constat: "Constat chiffré.", statut: {
    donnees: "Données réelles", calcul: "Calcul terminé", comparaison: "Aucune", validation: "Pas de validation terrain",
  }, run_id: "RUN1", page: "/historique/", image: null, preuves: [{ label: "Tableau", url: "/historique/a.csv", kind: "csv" }], ...over,
});

afterEach(() => vi.restoreAllMocks());

describe("vue d’ensemble des résultats", () => {
  it("affiche chaque résultat, le principal en tête, avec statut, exécution et fichiers", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify([
      entry({ id: "robustesse", rang: "principal", titre: "Robustesse" }),
      entry({ id: "pilote", titre: "Pilote", constat: null, periode: { debut: 2025, fin: 2025, libelle: "2025" } }),
    ]), { status: 200 }));
    render(<ResultsHub />);
    const articles = await screen.findAllByRole("article");
    expect(articles).toHaveLength(2);
    expect(within(articles[0]).getByText("Résultat principal")).toBeInTheDocument();
    expect(within(articles[0]).getByRole("link", { name: "Ouvrir « Robustesse »" })).toHaveAttribute("href", "/historique/");
    expect(within(articles[0]).getByText("RUN1")).toBeInTheDocument();
    expect(within(articles[1]).getByText("Ouvrir la page pour lire le résultat.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Pilote, 2025" })).toHaveAttribute("href", "#r-pilote");
    expect(screen.getByRole("link", { name: "Vue d’ensemble" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByText(/2 résultats publiés/)).toBeInTheDocument();
  });

  it("explique l’échec de chargement et propose de réessayer", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 500 }));
    render(<ResultsHub />);
    expect(await screen.findByRole("alert")).toHaveTextContent("HTTP 500");
    expect(screen.getByRole("button", { name: "Réessayer" })).toBeInTheDocument();
  });

  it("refuse un inventaire au format inattendu", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify([{ id: 1 }]), { status: 200 }));
    render(<ResultsHub />);
    expect(await screen.findByRole("alert")).toHaveTextContent("format de l’inventaire non reconnu");
  });
});
