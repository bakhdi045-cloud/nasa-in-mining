# Volumes conditionnels sur les images radar de Benguerir

Le propriétaire demande des approximations annuelles sur 2018–2025. Cette extension du [scénario optique](../20261125T150000Z-volumes-scenario/REPORT.md) utilise les archives publiques locales. Branche `feature/robustesse-benguerir`, départ `864778e1cd0d9880e65d5809243c1df142ba347c`, réalisation `8adedd2`. Les travaux préexistants sur le printemps et le dossier de l’éditeur restent hors de ces commits.

Le script vérifie les 276 fichiers du manifeste de téléchargement et reprend le support commun et les composites estivaux de l’atlas `20261119T022113123928Z`. Les deux rasters d’écart 2025–2020 sont reproduits cellule par cellule, masque compris. La nouvelle règle exploratoire exige un changement de même signe dans les deux polarisations. Elle est appliquée aux cinq intervalles consécutifs aux seuils de 1,5, 2 et 2,5 dB. Le résultat local figure dans `web/src/volumes/radar-surfaces.json` avec les dates et effectifs de l’emprise et du témoin. Le script et sa sortie sont versionnés. La page française `/volumes` reprend le seuil principal de 2 dB.

| Étés | Excès radar (ha) | Scénario à 20 % et 30 m (Mm³) |
|---|---:|---:|
| 2020–2021 | 118,07 | 7,08 |
| 2021–2022 | 128,69 | 7,72 |
| 2022–2023 | 131,38 | 7,88 |
| 2023–2024 | 114,90 | 6,89 |
| 2024–2025 | 82,38 | 4,94 |

Le volume conditionnel en m³ vaut l’excès en hectares multiplié par 10 000, par la part supposée excavée et par la profondeur supposée. Le signal combine changements de rugosité, humidité, dépôts et excavations. Le témoin géographique filtré peut différer en occupation du sol. La sensibilité au seuil est particulièrement visible en 2024–2025 (35,09 à 103,14 ha). L’incertitude sur la profondeur annuelle reste inconnue. L’archive radar exploitée commence en 2020. Les sept intervalles optiques conservent leur tableau propre. Une série de topographies datées et recalées sur terrain stable permettrait de tester ce scénario.

La première assertion navigateur avait une erreur de facteur dix dans la valeur attendue. Après vérification de la conversion hectares–m², le parcours passe avec les chiffres corrigés. Les commandes et résultats figurent dans [checks.json](checks.json).
