# Cartes radar des étés 2020 à 2025 à Benguerir

**37 cartes sont calculées sur les 46 dates Sentinel‑1A T154 téléchargées.** Le cas `benguerir-opera-history` propose **24 cartes saisonnières** de variation et de persistance en VV et VH, **sept cartes de qualité** dont le support commun, **deux cartes de l’écart 2025–2020** et **quatre cartes de récurrence** des hausses et baisses. Chaque carte est disponible en GeoTIFF géoréférencé sur la grille native UTM 29N et en PNG avec les contours. [Atlas local](../../../cases/benguerir-opera-history/output/index.html) · [Statistiques](../../../cases/benguerir-opera-history/output/statistics.csv) · [Couverture par date](../../../cases/benguerir-opera-history/output/coverage.csv).

Sur les 43 938 centres de cellules de l’emprise d’étude, les 162 731 du témoin initial et les 153 670 du témoin filtré, le support commun est de **100 %** pour cette série, à 30 m, après exclusion des valeurs invalides. Une cellule est retenue si ses observations VV et VH sont valides dans un même burst pour les 46 dates. Les observations des deux bursts ne sont jamais interchangées pour une même cellule entre les dates. Les cellules hors des zones figurent en transparent. [Guide du masque OPERA RTC-S1](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/#validity-mask).

## Méthode et résultats

Le [protocole 1.0.0](../../../cases/benguerir-opera-history/protocol.json) a été écrit après l’inventaire des dates et son empreinte a été enregistrée avant la lecture des pixels. Le calcul charge et vérifie les 276 originaux du [téléchargement](../20261119T011856Z-opera-download/REPORT.md). Pour chaque été, il calcule le rapport en dB entre les médianes des trois dernières et des trois premières acquisitions. La persistance demande que chacune des trois dates terminales ait dépassé 2 dB dans le même sens par rapport à la médiane de début d’été. Les deux groupes de dates sont distincts, sur une cadence de 12 jours. Pour l’écart entre 2025 et 2020, la méthode utilise une médiane par mois de juin à août, puis la médiane de ces trois valeurs mensuelles. Toutes les médianes sont d’abord calculées en puissance linéaire.

| Été | VV dans l’emprise | VV témoin filtré | VH dans l’emprise | VH témoin filtré |
|---|---:|---:|---:|---:|
| 2020 | 1,87 % | 2,41 % | 3,94 % | 4,38 % |
| 2021 | 2,43 % | 5,37 % | 4,52 % | 6,42 % |
| 2022 | 1,85 % | 4,23 % | 3,85 % | 5,55 % |
| 2023 | 3,15 % | 6,04 % | 5,40 % | 7,26 % |
| 2024 | 2,38 % | 1,89 % | 4,60 % | 3,46 % |
| 2025 | 3,15 % | 5,27 % | 6,57 % | 6,88 % |

Ces chiffres sont les parts de cellules avec une hausse ou baisse persistante au seuil de 2 dB. L’emprise présente une proportion plus faible que le témoin filtré dans cinq étés sur six, en VV et VH. En 2024, l’emprise dépasse le témoin pour les deux polarisations aux trois seuils testés, 1,5 dB, 2 dB et 2,5 dB. L’écart à 2 dB est d’environ +0,50 point de pourcentage en VV et +1,14 point en VH. Le sens de l’écart varie au seuil de 2,5 dB en VV pour 2020 et en VH pour 2025. Le tableau complet conserve le témoin initial et tous les seuils.

**Écart 2025–2020.** La médiane dans l’emprise est de **−0,32 dB en VV** et **−0,36 dB en VH**, contre **−0,13 dB** et **+0,11 dB** dans le témoin filtré. Les cartes de récurrence montrent au plus quatre étés de même signe pour un pixel donné, sur l’ensemble du domaine. Les résultats portent sur des mesures descriptives de rétrodiffusion et des comparaisons géographiques. La présence d’une variation n’attribue aucune opération minière. Les témoins ne sont pas appariés en relief ou occupation du sol et une évaluation par optique, pluie et terrain reste à réaliser sur ce cas. L’été 2024 constitue la lecture temporelle prévue au protocole et le résultat est désormais observé. Le pilote Sentinel‑1C/T045 2025 couvre une période et une visée différentes des cartes T154.

## Accès à l’atlas

Depuis la racine du dépôt dans PowerShell :

```powershell
.\.venv\Scripts\python.exe -m nasa_in_mining serve --port 8000
```

Ouvrir `http://127.0.0.1:8000/historique/`. La page permet de choisir l’été, la polarisation et la couche, de lire les dates et la légende et de télécharger le GeoTIFF. Le lien **Cartes 2020–2025** est aussi accessible depuis le pilote public. Le fichier `output/index.html` peut afficher l’atlas depuis le disque avec son dossier de cartes. L’atlas est en français.

## Passation et vérifications

- Run publié localement **`20261119T022113123928Z`**, second calcul **`20261119T022230505833Z`**, protocole SHA-256 `c1903f1cb9ed9594007add2f7284584673e789ebde69eb1ed7fdb972cb95f5e4`. [Manifeste](../../../cases/benguerir-opera-history/output/manifest.json). Il rattache **280 entrées** dont les 276 originaux, et **81 sorties** par exécution. La reproduction hors ligne donne 79 fichiers identiques octet pour octet. Seul l’identifiant du run diffère dans `index.html` et `summary.json`.
- Le [vérificateur](verify_maps.py) a contrôlé la grille, la transparence des données analytiques via les NoData GeoTIFF, la cohérence de la récurrence, 36 lignes de statistiques et **108 comparaisons cellule–été–polarisation** en relisant les GeoTIFF originaux. Les manifestes du pilote 2025 (43 sorties) et du cas NISAR (703 sorties) passent leur contrôle d’intégrité.
- TypeScript/Vite et **22 tests Vitest** réussis. **26 parcours Playwright** réussis sur l’application locale, dont la lecture de la carte d’un autre été, le téléchargement du GeoTIFF et la navigation sur ordinateur et mobile. Fin autonome en 100 s, port libre et zéro processus de test restant. [Vérifications](checks.json) · [Commandes](commands.log).
- Branche `feature/technical-closure`, HEAD `c33ae08a6e8a1de5f1273235602f8cefc877763b`. Calcul et application livrés localement avec code non commité. Le [script](../../../scripts/run_opera_history.py) est identifié par son empreinte dans le manifeste. La commande sans `--publish` crée un run de reproduction conservé sous `cases/benguerir-opera-history/runs/`.
