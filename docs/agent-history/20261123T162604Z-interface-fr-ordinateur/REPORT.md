# Interface ordinateur en français

Le propriétaire demande de consacrer l’interface et ses prochains développements à la version ordinateur en français. Le périmètre figure en tête du [README](../../../README.md) et dans les [consignes de travail](../../../AGENTS.md).

Le sélecteur de langue a été retiré de l’étude de surface NISAR, de son cas historique et du pilote OPERA. Le français s’applique aussi lorsqu’un lien contient l’ancien paramètre `lang` ou qu’une préférence a été mémorisée par une ancienne version. Les commandes des cartes MapLibre et les motifs de rejet liés au masque radar sont affichés en français. Les dictionnaires existants des autres langues restent dans les sources historiques. Les tests de contenu exigent des libellés français pour les données enregistrées.

L’[atlas interactif](../../../cases/benguerir-opera-history/output/atlas-interactif.html) utilise les boutons, la molette, le glisser à la souris et les touches du clavier. Le pincement et les gestes tactiles propres aux cartes ont été retirés. Playwright vérifie les parcours dans Chromium à 1 440 × 900. L’interface cible l’ordinateur sans filtrer les navigateurs selon leur appareil.

Le [script de rendu](../../../scripts/render_opera_viewer.py) a régénéré l’atlas à partir de l’index scientifique vérifié. Le contrôle par SHA-256 a porté sur les 703 fichiers manifestés de l’étude NISAR, les 43 fichiers du pilote public et les 81 fichiers de l’étude historique. Les exécutions correspondantes sont `20261118T035545Z`, `20261118T214803755657Z` et `20261119T022113123928Z`. Aucun calcul scientifique n’a été déclenché.

Le build TypeScript/Vite, les **20 tests Vitest** et les **10 parcours Playwright sur ordinateur** ont réussi. Les parcours couvrent les anciennes URL de langue, les cartes, l’impression et les exports. Le lanceur s’est terminé seul en 47 secondes, port libre et aucun processus de test survivant. [Vérifications](checks.json) · [Commandes](commands.log).

Travail livré localement et non commité sur `feature/technical-closure`, base `c33ae08a6e8a1de5f1273235602f8cefc877763b`.
