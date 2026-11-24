# Interface : vue d’ensemble de tous les résultats et skills front-end

**Mission (24 novembre 2026, 20:15Z)** : chercher et installer des skills front-end pour améliorer l’interface et le parcours utilisateur. Vérifier que l’interface donne accès à tous les résultats produits. Livraison locale : rien n’est poussé.

## Ce qui manquait

Avant cette mission, sept résultats publiés étaient répartis sur trois interfaces sans point d’entrée commun :

- La page d’accueil (étude NISAR) ne menait ni à l’atlas 2020–2025 ni à l’étude de robustesse. Il fallait passer par le pilote.
- L’atlas `/historique/` ne ramenait pas à l’application.
- Le printemps 2023 et la synthèse n’étaient accessibles que par l’en-tête de l’atlas.
- Le titre de l’accueil occupait presque tout le premier écran.

## Ce qui a été fait

- **Skills installés dans le projet (`.claude/skills/`)**, après lecture complète des fichiers :
  - `webapp-testing` (Anthropic, [source](https://github.com/anthropics/skills/tree/main/skills/webapp-testing)) : scripts Playwright pour piloter et tester l’app locale. Les scripts sont inoffensifs : un lanceur de serveurs et des exemples.
  - `web-design-guidelines` (Vercel, [source](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines)) : audit d’accessibilité et d’ergonomie. Ses règles sont figées dans le dépôt, sans appel réseau. Empreinte SHA-256 de `references/command.md` vérifiée : `d246b026…0e234`, valeur épinglée par l’auteur.
  - `frontend-design` (Anthropic) était déjà installé comme extension et a guidé la conception.
  - Les règles typographiques anglaises de `web-design-guidelines` (titres en capitales, guillemets anglais) ne s’appliquent pas : l’interface est en français.
- **Vue d’ensemble `/resultats`** ([ResultsHub.tsx](../../../web/src/resultats/ResultsHub.tsx)).
  - Une frise des années couvertes par chaque résultat, de 2020 à 2026. Chaque barre mène à sa fiche.
  - Une fiche par résultat, le résultat principal en tête : question, constat chiffré, données, statut en quatre volets (données, calcul, comparaison, validation), identifiant d’exécution et lien vers la page.
  - Les fichiers publiés sont listés sous chaque fiche, et la page se termine sur les limites communes.
  - Le volet « Validation » est en ocre sur chaque fiche : aucun résultat n’est validé sur le terrain.
- **Inventaire serveur `/api/resultats`** ([resultats.py](../../../src/nasa_in_mining/resultats.py)).
  - Chaque constat est recalculé à la demande depuis les CSV et JSON publiés. Aucun chiffre n’est saisi à la main.
  - Un résultat absent ou mal formé est omis, sans erreur. Le printemps 2023, encore non commité par l’autre agent, apparaît parce que ses fichiers sont présents.
  - La clé d’analyse aveugle (`optique/analyste`) n’est jamais listée.
- **Navigation commune** ([SiteNav.tsx](../../../web/src/components/SiteNav.tsx)) sur l’accueil, le cas v2, le pilote et la vue d’ensemble : Vue d’ensemble, Étude NISAR, Pilote public 2025, Cartes 2020–2025.
  - Elle remplace les liens en double du pilote et de l’accueil, en gardant leurs libellés pour les tests existants.
  - La page active est marquée.
- **Retour depuis l’atlas** : un lien « Vue d’ensemble de tous les résultats publiés » a été ajouté en tête de la section de robustesse ([render_robustness_page.py](../../../scripts/render_robustness_page.py)).
  - J’ai régénéré `section.html` et `atlas-interactif.html`. L’atlas ne diffère que par cette ligne ; le lien du printemps posé par l’autre agent est conservé.
- **Accueil** : le titre-question est limité à trois lignes sur un écran d’ordinateur, si bien que la carte apparaît dans le premier écran.

## Résultats affichés (exécutions publiées, constats calculés depuis les fichiers)

| Résultat | Exécution | Constat affiché |
|---|---|---|
| Robustesse 2020–2025 (principal) | `20261124T183314892396Z` | 2024, seuil 2 dB : +1,41 point en VH (IC 95 % +0,76 à +2,07), +0,73 en VV (+0,01 à +1,42), fragile à 2 km ; autres combinaisons : 0 excès, 7 déficits, 3 non distinguables |
| Printemps 2023 (autre agent, non commité) | `MAM23-aa70f1f5db03034e` | −1,76 point en VH, −1,63 en VV |
| Atlas 2020–2025 | `20261119T022113123928Z` | 37 cartes, 46 dates |
| Synthèse des six étés | `PORT-a85ff36990739702` | 12 images optiques, pluie sur 46 passages |
| Pilote public 2025 | `20261118T214803755657Z` | VV 6,0 % contre 8,4 % ; VH 8,7 % contre 8,9 % |
| Étude NISAR 2026 | `20261118T035545Z` | 16 fenêtres sur 18 ; 1 des 8 fenêtres avec référence au‑dessus du double du témoin ; −0,02 dB |
| Cas v2 cohérence | `20261115T150945Z` | 15 paires sur 17 ; 13/13 au-dessus du témoin, intervalle excluant 1 pour 2 paires |

Aucun calcul scientifique n’a été relancé. Les sorties historiques sont intactes (81/81 et 43/43).

## Vérifications

Voir [checks.json](checks.json) et [commands.log](commands.log).

- Python : 6 nouveaux tests ([test_resultats.py](../../../tests/test_resultats.py)) et la suite complète.
- Vitest : 23/23, dont 3 nouveaux. Typecheck et build OK.
- E2E : 14/14, dont le nouveau parcours clavier [resultats.spec.ts](../../../web/e2e/resultats.spec.ts) avec audit axe.
  - Le premier passage a échoué sur 3 tests pour un contraste de 4,2:1 (`--ink-3`), corrigé en `--ink-2`.
- Les 37 fichiers de preuve listés répondent en 200.
- Captures : [vue-ensemble.png](captures/vue-ensemble.png), [resultat-principal.png](captures/resultat-principal.png).

## Limites et suites

- Les pages statiques de la synthèse (`portfolio/`) et du printemps appartiennent à l’autre agent : elles n’ont pas encore de lien vers la vue d’ensemble, et je n’y ai pas touché. L’en-tête de l’atlas (`render_opera_viewer.py`) est aussi en cours de modification par cet agent.
- La page d’accueil reste l’étude NISAR, pour ne pas casser les liens partagés. Faire de `/resultats` la page d’accueil est une décision à prendre par l’équipe.
- Les skills installés seront chargés à la prochaine session Claude Code ouverte dans ce dépôt.
- Pas de clone vierge rejoué.
