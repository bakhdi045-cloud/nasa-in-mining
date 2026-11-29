# Rapport PDF détaillé du suivi des travaux

**Demande (29 novembre 2026).** « Générer un autre [rapport] encore plus détaillé en PDF » sur la partie suivi des travaux. Livraison locale : rien n'est poussé.

## Livré

- [docs/rapports/rapport-suivi-travaux-benguerir.pdf](../../rapports/rapport-suivi-travaux-benguerir.pdf) : 15 pages, environ 2,2 Mo. Il contient :
  - couverture et sommaire ;
  - synthèse, contexte, données (scènes par été) ;
  - méthode (variables, étiquettes par été et par classe, scores par classe, matrice de confusion, règles de comptage) ;
  - résultats 2015–2025 (3 graphiques, 2 tableaux, 2 cartes) ;
  - changement de catalogue et corrections (gains par bande, raccords 2018 et 2019, tentatives, décision 1.0.6, journal des amendements) ;
  - secteurs à reconnaître (carte, justifications, questions de terrain, comparaison des méthodes, sensibilité, test rétrospectif avec planches d'images) ;
  - l'outil (captures), vérifications, limites, prochaines étapes, annexe des fichiers.
- [scripts/build_rapport_suivi_pdf.py](../../../scripts/build_rapport_suivi_pdf.py) : toutes les valeurs sont lues dans les fichiers publiés. Il en sort :
  - les surfaces : `cases/benguerir-suivi-surfaces/output`, calcul `20261128T190229003129Z` ;
  - les secteurs : `cases/benguerir-secteurs-reconnaissance/output`, calcul `20261128T195551431314Z` ;
  - les amendements et les étiquettes.

  Seules les descriptions de méthode sont rédigées. Aucun calcul scientifique n'a été relancé.

## Commandes

| Commande | Résultat |
|---|---|
| `python scripts/build_rapport_suivi_pdf.py` | PDF écrit |
| Rendu des pages avec pypdfium2 (installé dans le dossier temporaire de la session, hors du projet) | 15 pages examinées visuellement |

Le Python système (reportlab 4.5.1, matplotlib 3.10.8) est utilisé, car reportlab n'est pas une dépendance du projet.

**Corrections faites après relecture des pages** :
- trait d'union insécable (absent de la police Arial) remplacé ;
- titre « Sommaire » retiré du sommaire ;
- légendes des graphiques et marge haute corrigées ;
- noms des bandes traduits en français ;
- cadres des secteurs lisibles sur les verses ;
- titre « Sensibilité » gardé avec son tableau.

## Limites

Ce sont celles de l'étude, rappelées dans le PDF :
- étiquettes non relues ;
- surface lisse 2015–2017 non publiée (décision a posteriori 1.0.6) ;
- aucune validation terrain ;
- relecture à l'aveugle des secteurs non réalisée.

Le PDF reflète le dépôt à la date de génération ; il faut le régénérer après tout nouveau calcul.
