# Zoom de l’atlas radar historique

L’utilisateur ne pouvait pas agrandir les cartes de l’atlas Benguerir 2020–2025. Le visualiseur offre désormais un zoom de ×1 à ×8, des boutons +/− et Recentrer, le zoom à la molette ou par pincement, le déplacement par glisser et les raccourcis +/−, flèches et 0. Le cadrage se conserve quand on change de couche ou d’année. Le zoom agrandit les pixels de la carte sur la grille native de 30 m.

L’adresse `/historique/` (et `/historique/index.html` côté serveur) ouvre la [version interactive](../../../cases/benguerir-opera-history/output/atlas-interactif.html). Ce fichier fonctionne aussi depuis le disque avec les cartes à côté. Le [script de génération](../../../scripts/render_opera_viewer.py) vérifie l’HTML source contre le manifeste et intègre le [script du visualiseur](../../../cases/benguerir-opera-history/atlas_zoom.js). Relancer la génération après remplacement de la sortie scientifique. Un serveur déjà démarré doit être relancé pour charger la route mise à jour.

Le [calcul historique](../20261119T021635Z-opera-maps/REPORT.md) `20261119T022113123928Z` conserve son HTML scientifique `output/index.html` et son manifeste. Les **81 sorties manifestées**, dont les **37 cartes**, ont été vérifiées par SHA-256. Le manifeste et l’index scientifiques publiés correspondent à leurs exemplaires archivés. Le visualiseur est un fichier de présentation ajouté à côté. Aucun calcul scientifique supplémentaire.

Les **quatre parcours Playwright ciblés** ont réussi sur ordinateur et mobile, y compris pincement et maintien du zoom entre deux années. Fin autonome en 9 s, port libre et aucun processus de test en attente. Le fichier HTML ouvert directement dans Chromium a chargé sa carte et passé le zoom à 150 %. Un premier essai de contrôle hors ligne a échoué parce que PowerShell modifiait un sélecteur français transmis sur stdin. La relance utilise un sélecteur ASCII. [Vérifications](checks.json) · [Commandes](commands.log).

Travail local non commité sur `feature/technical-closure`, base `c33ae08a6e8a1de5f1273235602f8cefc877763b`.
