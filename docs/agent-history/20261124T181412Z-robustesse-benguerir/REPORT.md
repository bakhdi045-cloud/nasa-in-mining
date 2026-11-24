# Robustesse des changements radar observés à Benguerir (24 novembre 2026)

L'étude porte sur l'emprise de recherche cartographiée de Benguerir (OSM way 638354631), sans données ni confirmation OCP. Toutes les sources sont publiques. L'écart de 2024 était connu avant ce travail : **toute l'analyse est rétrospective**, ce n'est pas une préinscription.

**Résultat principal.** Les témoins sont appariés en pente et en couverture du sol. Au seuil de 2 dB, l'excès de 2024 **persiste en VH : +1,41 point**, avec un IC 95 % de +0,76 à +2,07 en blocs de 1 km et de +0,46 à +2,38 en blocs de 2 km. **En VV, il est fragile : +0,73 point.** L'IC 95 % va de +0,01 à +1,42 en blocs de 1 km, et l'intervalle en blocs de 2 km (−0,19 à +1,67) contient 0. Les dix autres combinaisons été × polarisation donnent **7 déficits, 3 écarts non distinguables de 0 et aucun excès**. La seconde géométrie, Sentinel‑1A T045, donne aussi un excès en 2024 dans les deux polarisations. [Figure des six étés](../../../cases/benguerir-opera-robustness/output/figure_six_etes.png) · [CSV](../../../cases/benguerir-opera-robustness/output/robustness.csv) · [Carte des témoins](../../../cases/benguerir-opera-robustness/output/maps/temoins_apparies.png).

## 1. Demande, périmètre, décisions

- Demande : le prompt « Évaluer la robustesse des changements radar observés à Benguerir », en quatre priorités, avec restitution dans `/historique/`. Départ : [AGENTS.md](../../../AGENTS.md), [PLAN_ETUDE](../../research/2026-11-18-public-data/PLAN_ETUDE.md) et le [rapport des cartes](../20261119T021635Z-opera-maps/REPORT.md).
- Le [protocole complémentaire 1.0.0](../../../cases/benguerir-opera-robustness/protocol.json) a été versionné avant tout nouveau calcul (`9b52fef`, 18:19 UTC, SHA-256 `107828bd…`). Il fixe :
  - les témoins et la métrique ;
  - les seuils principal et de sensibilité ;
  - la méthode d'incertitude ;
  - la règle d'échantillonnage Sentinel‑2 ;
  - la pluie et les règles T045.
- Un [amendement 1.0.1](../../../cases/benguerir-opera-robustness/protocol_amendment_1.0.1.json) a été écrit avant toute lecture de pluie. Il remplace l'accès IMERG demi-horaire de GES DISC par NASA POWER. La raison est l'accès : `EULA Acceptance Failure` (HTTP 403/401, voir `logs/imerg_access_probe.log`).
- Les méthodes historiques sont inchangées. Le run `20261119T022113123928Z` est conservé intact : ses 81 sorties sont toujours identiques à son manifeste. Les cartes radar ne sont pas modifiées.

## 2. Git

- Branche **`feature/robustesse-benguerir`** (locale, non poussée), créée depuis `feature/technical-closure`.
- **SHA de départ : `c33ae08a6e8a1de5f1273235602f8cefc877763b`**. L'arbre comportait des travaux d'équipe non commités (pilote public, historique OPERA, atlas, interface française, plan de recherche). Je les ai commités **tels quels** dans `7816aef`, avant tout changement, pour séparer mon travail.
- Commits de la mission, dans l'ordre :
  - `9b52fef` protocole ;
  - `d621db8`, `229ca4e` contexte public et calcul apparié ;
  - `7894e09` pluie POWER ;
  - `c52c21d` code du run publié ;
  - `23bc729`, `5c6703b` pluie ;
  - `fce22b3`, `750237a` sélection et téléchargement T045 ;
  - `ec3dc7b`, `b04d22c` script optique ;
  - `fb7d7b5` publication de la robustesse ;
  - `7ba6b66` stockage octet pour octet ;
  - `252b4ae` T045 ;
  - `d08cbd0` puis `0f4ad13` première publication optique, retirée ;
  - `b168095` étirement d'affichage ;
  - `709b2d9` route, section `/historique/` et test E2E ;
  - `1b2d222` optique republiée et page.
  
  Le commit qui contient ce rapport suit.
- **Agent parallèle.** Pendant la mission, un autre agent a créé une synthèse « portfolio » ([sa trace](../20261124T182745Z-portfolio-benguerir/REPORT.md)) qui réutilise mes résultats appariés. Ses fichiers ne sont pas commités et je ne les ai pas modifiés : `scripts/portfolio_context.py`, `render_portfolio.py`, `cases/benguerir-opera-history/output/portfolio/`, `protocole-portfolio.json`, `rapport-portfolio.html`, `atlas_zoom.js`, `web/e2e/portfolio.spec.ts`, ses lignes du README et de `scripts/render_opera_viewer.py`. Pour ces deux fichiers partagés, **seul mon bloc** a été indexé et commité. `cases/benguerir-opera-history/output/atlas-interactif.html` est un fichier de présentation généré (`python scripts/render_opera_viewer.py`) : il contient aussi le lien portfolio de l'autre agent. Il reste donc non commité.

## 3. Calculs (identifiants)

| Run | Objet | Code | Statut |
|---|---|---|---|
| `20261124T182515078091Z` | P1, premier calcul | non commité | non publié (essai) |
| `20261124T183003413205Z` | P1 publié puis retiré | `7894e09` | `code_dirty` faussé par des fichiers étrangers ; retiré dans `runs/withdrawn_publication_…` |
| **`20261124T183314892396Z`** | **P1 publié** (`output/`) | `c52c21d`, propre | 11 sorties vérifiées |
| `20261124T183133303990Z`, `20261124T193458518737Z` | P1 reproductions | `7894e09`, `1b2d222` | 10/11 identiques ; `summary.json` identique hors identifiant |
| **`20261124T183537363074Z`** | P3 pluie (`pluie/`) | `23bc729` | publié ; reproduction `pluie_20261124T193624504159Z` : 4/5 identiques (hors `summary.json`, qui contient l'identifiant) |
| **`20261124T185501813761Z`** | P4 T045 (`t045/`) | `7ba6b66` | publié ; non reproduit |
| `20261124T184336267268Z` | P2 Sentinel‑2 | `b04d22c` | publié puis retiré (planches saturées, affichage seulement) |
| **`20261124T191205641904Z`** | P2 Sentinel‑2 (`optique/`) | `709b2d9` | publié ; les 243 unités et toutes les valeurs sont identiques au run précédent (`logs/optical_reproduction.log`) |

À l'intérieur du domaine historique, la persistance recalculée sur la grille étendue est **identique cellule pour cellule** aux GeoTIFF publiés : 206 669 cellules, 12 combinaisons été × polarisation, 0 écart. Les 72 lignes de témoins historiques sont égales à `statistics.csv`. Le contrôle est bloquant dans le script.

## 4. Résultats par priorité

**P1 · Témoins appariés et incertitude.**
- Témoins : huit secteurs de 45° entre 1 et 10 km de l'emprise. Ils excluent les emprises minières publiques avec une marge de 500 m : OSM quarry et parcelles industrielles (862 polygones, base OSM 2026‑11‑24T18:19Z), Maus et al. 2022 (3 polygones).
- Ils excluent aussi le bâti et l'eau WorldCover 2020 (+90 m) et la couche d'exclusion OSM du pilote.
- Appariement exact sur 12 strates couverture × pente. Sources : ESA WorldCover 2020 v100 (début de période) et Copernicus DEM GLO‑30 (DSM 2011–2015, antérieur à la période).
- Surface comparée : **39,53 km² sur 39,54**. 0,0126 km² (14 cellules : arbres, arbustes, bâti) n'ont pas d'équivalent extérieur.
- Témoins appariés : 519 km². Pente moyenne : emprise 4,8°, témoins repondérés 4,7° (différence standardisée 0,02), témoin historique filtré 3,0° (0,43).
- Bootstrap : 2 000 tirages par blocs spatiaux. En blocs de 1 km, 64 blocs dans l'emprise et 729 dans les témoins ; en blocs de 2 km, 23 et 233. 23 blocs suffit à la règle des 20 blocs, mais reste peu.
- Corrélogramme rétrospectif de l'indicateur de persistance : 0,18 à 30 m, 0,02 à 150 m, moins de 0,01 à 1 km.

| 2 dB | 2020 | 2021 | 2022 | 2023 | **2024** | 2025 |
|---|---|---|---|---|---|---|
| VV appariés | −0,15 [−0,59 ; 0,28] | −2,86 [−3,46 ; −2,25] | −2,17 [−2,65 ; −1,58] | −2,00 [−2,47 ; −1,53] | **+0,73 [+0,01 ; +1,42]** | −2,12 [−2,82 ; −1,39] |
| VV témoin historique filtré | −0,55 | −2,94 | −2,38 | −2,89 | +0,50 | −2,12 |
| VH appariés | +0,03 [−0,43 ; 0,49] | −2,07 [−2,75 ; −1,40] | −1,71 [−2,21 ; −1,18] | −1,28 [−1,76 ; −0,80] | **+1,41 [+0,76 ; +2,07]** | −0,32 [−1,12 ; 0,50] |
| VH témoin historique filtré | −0,45 | −1,90 | −1,70 | −1,86 | +1,14 | −0,31 |

L'appariement augmente l'excès de 2024 (VV +0,50 → +0,73 ; VH +1,14 → +1,41) et ne change le sens d'aucun été. Sensibilité en 2024 :
- à 2,5 dB : VV +0,85 [+0,31 ; +1,37] et VH +1,04 [+0,50 ; +1,57] ;
- à 1,5 dB : VV +0,75 [−0,16 ; +1,62] (contient 0) et VH +1,74 [+0,92 ; +2,58].

Les secteurs pris un à un dispersent fortement : en 2024 VH, de −1,2 à +3,3 points.

**P2 · Sentinel‑2.**
- Douze scènes L2A de la tuile 29SPR, toutes 100 % claires sur les unités. Les fenêtres sont fixées depuis les dates T154 ([scènes](../../../cases/benguerir-opera-robustness/optique/scenes.csv)).
- 243 unités de 90 m, toutes observables. Il n'y a que **9 unités signalées dans l'emprise** sur six étés : les blocs ayant au moins 7 cellules persistantes sur 9 y sont rares.
- **Aucune lecture visuelle n'a été faite et aucun lecteur n'est déclaré.** Seules les comparaisons automatiques (ΔNDVI, ΔB11) sont chiffrées.

| Classe automatique | Témoins : signalés (54) | Témoins : non signalés (90) | Emprise : signalés (9) | Emprise : non signalés (90) |
|---|---:|---:|---:|---:|
| Changement visible | 48 | 11 | 5 | 42 |
| Aucun changement discernable | 6 | 79 | 4 | 48 |

- Accord : 127 sur 144 dans les témoins, 53 sur 99 dans l'emprise ; 0 unité inobservable.
- L'optique distingue nettement les secteurs signalés des secteurs non signalés dans les témoins. Dans l'emprise, près de la moitié des unités non signalées changent visiblement : 12 sur 15 en 2024.
- Le radar persistant ne résume donc pas l'activité de surface visible de la mine.
- Le seuil (95e centile de 15 unités témoins non signalées par été) est grossier. Les lignes de base de traitement Sentinel‑2 diffèrent entre dates, sans harmonisation radiométrique.
- Livrables : [planches en aveugle](../../../cases/benguerir-opera-robustness/optique/planches/), avec la clé dans `optique/analyste/` (non servie par l'application), et [accords](../../../cases/benguerir-opera-robustness/optique/accord_radar_optique.csv).
- Fiches observées : une concordance et une divergence. Aucun cas indéterminé n'a été observé.

**P3 · Pluie.**
- Source : IMERG via NASA POWER, cumuls quotidiens UTC à 0,1° (Final Run, version non indiquée par POWER), 9 points.
- 72 h correspond aux jours UTC J−3 à J−1, 7 j à J−7 à J−1. La fenêtre s'arrête à 00:00 UTC, environ 6,5 h avant le passage.
- Aucune valeur manquante. Cumul 72 h compris entre **0 et 2,03 mm**. Seules 4 acquisitions sur 46 dépassent 1 mm sur 72 h.
- Co‑variation entre dates successives : une seule transition « ensemble » (VH, 11 juillet 2021), aucune « localisée ». Les 79 autres sont mixtes ou faibles, car les médianes varient rarement d'au moins 0,5 dB.
- Les étés sont secs : la pluie n'explique pas l'excès de 2024. Les autres sources d'humidité (arrosage, pluie entre 00:00 UTC et le passage) restent possibles et non mesurées.
- Livrables : [CSV par acquisition](../../../cases/benguerir-opera-robustness/pluie/pluie_acquisitions.csv) · [figure](../../../cases/benguerir-opera-robustness/pluie/figure_pluie_radar.png).
- Un premier essai POWER sans `time-standard=UTC` n'a renvoyé que des valeurs manquantes. Il est conservé dans `logs/fetch_power_attempt1_lst_all_missing.log`.

**P4 · Seconde géométrie T045 (Sentinel‑1A, ascendante, ~18:33 UTC).**
- Admissibles : 2020, 2021, 2023, 2024 et 2025. **2022 est exclu** pour un intervalle de 24 jours entre le 3 et le 27 août. Sentinel‑1B et Sentinel‑1C sont exclus ; le pilote S1C 2025 reste un cas distinct.
- Volume : 30 dates, 180 fichiers, 877 Mo, vérifiés par taille, MD5, empreinte SHA-256 et grille, alignés sans rééchantillonnage.
- Dates appariées à +4 ou −8 jours des dates T154 ([table](../../../cases/benguerir-opera-robustness/t045/dates_appariees.csv)).
- Support commun complet : 43 924 cellules d'emprise et 577 172 cellules témoins.

| 2 dB, T045 | 2020 | 2021 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| VV | +0,46 (≈0) | −1,92 | −1,26 | **+1,40 (excès)** | −0,67 |
| VH | +1,19 (excès) | −1,12 | −0,85 | **+2,26 (excès)** | +0,72 (excès) |

- Le signe concorde avec T154 pour 2021, 2023 et 2024 (VV et VH) et pour 2025 VV. Il diverge pour 2020 VH et 2025 VH : excès en T045, écart nul en T154.
- La localisation des cellules persistantes concorde peu. L'indice de Jaccard va de 0,04 à 0,11, et il est plus élevé dans l'emprise en 2024 VV (0,107 contre 0,045 dans les témoins).
- Les cellules concordantes forment des alignements dans le sud de l'emprise ([carte](../../../cases/benguerir-opera-robustness/t045/carte_accord_divergence.png)).

## 5. Restitution

- `/historique/` affiche **d'abord** le graphique des six étés et la réponse calculée, puis les témoins, Sentinel‑2, la pluie, T045 et les fiches. Viennent ensuite les liens CSV, GeoTIFF et SVG, puis l'atlas scientifique inchangé.
- Page en français, pour ordinateur, avec navigation interne au clavier et tableaux repliables. Elle est générée par `scripts/render_robustness_page.py`, puis `scripts/render_opera_viewer.py`.
- La route `/historique/robustesse/` ne sert que `output`, `pluie`, `optique` (sans `analyste/`), `t045` et `site`.

## 6. Vérifications

Toutes les vérifications ont été lancées depuis la racine, sauf mention contraire. Le détail est dans [checks.json](checks.json) et [commands.log](commands.log).
- Python : 148 tests OK en 908 s (machine chargée).
- Web : typecheck, Vitest 20/20 et build, code 0.
- `npm run e2e` : 12/12, dont le nouveau parcours `robustesse.spec.ts` (graphique en premier, clavier, fiches, fichiers servis, clé analyste refusée en 404). Fin autonome en 53 s, port libre, aucun survivant.
- [verify_robustness.py](verify_robustness.py) : OK. Les quatre manifestes sont vérifiés, ainsi que les 81/81 et 43/43 sorties historiques, les chiffres clés de 2024 et les témoins historiques.

## 7. Sources (publiques)

- **Radar.** OPERA RTC‑S1 v1.0 (JPL/ASF), T154 et T045.
- **Relief.** Copernicus DEM GLO‑30, sur AWS Open Data.
- **Couverture du sol.** ESA WorldCover 2020 v100, CC BY 4.0.
- **Emprises minières et zones exclues.** OpenStreetMap (ODbL) et Maus et al. 2022, doi:10.1594/PANGAEA.942325 (CC BY‑SA 4.0).
- **Optique.** Sentinel‑2 L2A via Earth Search (Copernicus).
- **Pluie.** NASA POWER IMERG_PRECTOT.
- Provenance, empreintes et heures de lecture : [inputs/provenance.json](../../../cases/benguerir-opera-robustness/inputs/provenance.json), [power_provenance.json](../../../cases/benguerir-opera-robustness/inputs/power_provenance.json).

## 8. Limites et suite

- **Mesure, pas cause.** L'étude mesure la rétrodiffusion et ses écarts aux témoins. La corroboration est partielle : T045 concorde sur le signe de 2024, mais la localisation des cellules persistantes concorde peu. Les causes restent indéterminées : travaux, humidité, rugosité, végétation, arrosage.
- **Appariement.** Il repose sur WorldCover. Une partie de l'emprise y est classée prairie ou culture, et le sol nu d'une fosse active n'a pas d'équivalent naturel exact. La pente vient d'un DSM antérieur à la période.
- **Dispersion des secteurs.** Les secteurs pris un à un dispersent fortement, et l'intervalle VV de 2024 dépend de la taille des blocs.
- **IMERG.** L'IMERG demi-horaire de GES DISC reste inaccessible tant que le titulaire du compte Earthdata n'accepte pas la licence GES DISC. Les cumuls quotidiens excluent la pluie du matin du passage.
- **Lecture visuelle.** Aucune n'a été faite. Une relecture des planches en aveugle par une personne extérieure, avec déclaration du lecteur, renforcerait la corroboration optique.
- **Non rejoués.** Reproduction de T045, clone vierge, `npm ci`.
