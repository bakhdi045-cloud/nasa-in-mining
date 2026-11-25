# Benguerir : résultat du test de volumétrie ASTER de 2018 à 2025

Le propriétaire a approuvé l’essai proposé dans la [note sur la géologie et les modèles d’altitude](../20261125T102746Z-geologie-volumes/REPORT.md). La carte mesurée est publiée localement dans **Images optiques → Relief ASTER**. **Le déblai, le remblai et la masse de matériaux extraits restent indéterminés.** La carte présente des différences relatives de hauteur et leurs surfaces pour une seule paire exploitable. Le changement spectral Sentinel‑2 et les surfaces ASTER sont des observations de nature et de résolution différentes.

## De la couverture catalogue à la hauteur utilisable

Les 11 produits AST14DEM V004 identifiés pour les années extrêmes ont été téléchargés avec l’accès Earthdata configuré localement et vérifiés contre leurs sommes de contrôle NASA. Les GeoTIFF bruts demeurent dans le cache local. Les métadonnées décrivent des modèles relatifs UTM 29N à 30 m, avec un fond de −9999. Les GeoTIFF ne déclarent pas cette valeur en tant que NODATA. Elle a été masquée explicitement, puis le support valide a été érodé autour des lacunes avant projection. Les dates, les versions, les empreintes et les pourcentages observables natifs sont disponibles dans l’[inventaire des onze produits](../../../cases/benguerir-opera-history/output/relief-inventaire.json). Deux fiches du 21 juin 2025 représentent le même instant.

Le protocole exploratoire a été fixé dans `c4c6400` après examen des métadonnées et avant le premier calcul des différences. La paire principale (27 mai 2018, 21 juin 2025) et la paire de contrôle (11 mai 2018, 16 mars 2025) ne disposent d’aucune cellule commune valide dans la mine. Le 27 mai, la couverture native réelle représente 3,82 % de l’emprise, malgré une empreinte catalogue entièrement couvrante. Le 11 mai, elle est nulle. L’accord des altitudes avec la topographie extérieure est aussi insuffisant. Ce résultat est conservé sous `ASTER-c5f59eb941160261`. [Protocole](../../../cases/benguerir-aster/protocole.json) · [Diagnostics et empreintes](../../../cases/benguerir-opera-history/output/relief/resume.json).

## Paire de repli exploratoire

Après le résultat initial, les 11 produits ont été examinés individuellement sur la couverture native de la mine et la qualité du calage sur les terrains témoins (groupe de calage uniquement). Les critères appliqués sont une couverture d’au moins 80 %, une corrélation de rang d’au moins 0,65 et un décalage optimal à l’intérieur de la fenêtre de recherche de ±3 cellules. Le repli est rétrospectif et ne remplace pas le test à quatre dates. Les seules dates retenues sont le **20 février 2018 et le 16 mars 2025**. Pour février, deux scènes voisines sont présentes dans le catalogue. Seule `G3671323278-LPCLOUD` est utilisable dans la mine. En mars, le produit retenu est `G3914360163-LPCLOUD`.

Le calage s’appuie sur Copernicus GLO‑30 et des témoins extérieurs filtrés par WorldCover 2020 (sol nu), l’emprise historique et la faible variation optique entre 2018 et 2025. L’hypothèse de stabilité est évaluée sur archives. Le décalage horizontal et le biais vertical sont ajustés sur 36 blocs de 1,2 km. Les 34 blocs suivants fixent le seuil de détection à **55,97 m**, le 95e centile des différences absolues du témoin après correction. Dans les 37 blocs réservés pour le contrôle (7 949 cellules), **3,52 %** des cellules franchissent le seuil. Le biais médian y est de −0,07 m et le 95e centile des valeurs absolues des médianes par bloc atteint **24,18 m**. Les corrélations de rang entre modèles recalés et référence sur le groupe de contrôle sont 0,799 et 0,966. Les blocs sont disjoints ; leur voisinage peut laisser persister de la corrélation spatiale.

| Signal topographique apparent | Surface |
| --- | ---: |
| Baisse dépassant le seuil | 251,73 ha |
| Hausse dépassant le seuil | 1 051,02 ha |
| Différence sous le seuil, égalité incluse | 2 650,50 ha |
| Surface totale comparable sur la grille à 30 m | 3 953,25 ha |

La paire de repli `ASTER-PAIR-212ddb7011e71eaf` n’a aucune seconde paire indépendante pour confirmer la direction et la hauteur dans la mine. Les GeoTIFF fournis expriment la différence de hauteur et les classes observées. L’absence de bande de confiance stéréo par pixel dans les fichiers téléchargés, le bruit spatial et la sensibilité locale limitent l’attribution. Un écart entre deux modèles de surface peut refléter un déplacement de matériau, une erreur stéréo ou une différence de surface visible. Les seuils sont également trop élevés pour isoler les couches de quelques mètres décrites dans l’étude géologique. Un calcul volumétrique suffisamment étayé demanderait une autre topographie datée, de meilleure précision, couvrant les mêmes secteurs. À défaut, le suivi optique de l’avancement des fronts reste exploitable en hectares. [Carte](../../../cases/benguerir-opera-history/output/relief-paire/carte.png) · [Mesures et manifeste](../../../cases/benguerir-opera-history/output/relief-paire/resume.json) · [Produit NASA](https://doi.org/10.5067/ASTER/AST14DEM.004).

## Reproduction et passation

Branche `feature/robustesse-benguerir`, départ `2884d959011fd471c37c98f31a8f5f64f823a130`, protocole et sélection initiale `c4c6400`, code de calcul et résultats `cd3ffe4b46d7d7c6c42167759b7695eea59d9550`. Les manifestes référencent les sources et les scripts de calcul par SHA‑256. Les fichiers de l’étude du printemps 2023 (README, atlas, générateur, test, résultats et passation) et `.vscode/` étaient déjà présents dans l’arbre local et restent à part. Les identifiants Earthdata sont utilisés exclusivement pour accéder aux données publiques sur le serveur autorisé. Publication locale.

Depuis la racine avec PowerShell et l’environnement scientifique du dépôt :

```powershell
.\.venv\Scripts\python.exe scripts/fetch_aster_benguerir.py --all-endpoints
.\.venv\Scripts\python.exe scripts/run_aster_benguerir.py
.\.venv\Scripts\python.exe scripts/screen_aster_benguerir.py --output .cache/aster-benguerir/controle-inventaire.json
.\.venv\Scripts\python.exe scripts/run_aster_single_pair.py --inventory .cache/aster-benguerir/controle-inventaire.json --output .cache/aster-benguerir/essai-repli
.\.venv\Scripts\python.exe docs/agent-history/20261125T103303Z-aster-deblais/verifier.py
```

Pour reproduire le manifeste à l’identique, utiliser `scripts/run_aster_single_pair.py` sans argument : le manifeste inclut le nom du fichier d’inventaire en entrée. Les deux calculs ont été reproduits contre leur publication. Le vérificateur séparé contrôle les 11 empreintes de source, les sept produits cartographiques, le décompte intégral des classes et 512 différences interpolées indépendamment à partir des GeoTIFF natifs. Trois parcours Chromium ont réussi, et l’accès sur le serveur utilisateur au port 8000 a été vérifié. [Contrôles](checks.json) · [Commandes](commands.log).
