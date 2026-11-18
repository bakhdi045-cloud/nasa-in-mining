# Mission : terminer les vérifications techniques avant la collecte humaine

Travaille dans `nasa-in-mining`, **Benguerir OCP uniquement**. Exécute les corrections et laisse une trace exploitable, pas seulement un plan. Lis `AGENTS.md`, `docs/AGENT_HANDOFF.md`, le README et `docs/audit/2026-11-18-readiness/REVIEW.md`.

Point reçu : branche `feature/independent-reference-readiness`, HEAD `fde51cd67c16f6f7f4fd04b87125ff9f02fbbe6f`, run publié `20261118T020728Z`, protocole 1.2.0, paquet `PK-61e8c6ff068319c9`. Vérifie l'état réel avant de poursuivre. Préserve `.vscode/`, les travaux non commités de cette revue et tous les résultats historiques ; ne touche pas à `NASA_SAR`.

La revue a confirmé 130 tests Python, 22 tests web, 286 entrées et 703 sorties conformes, 104 couches/rasters radar inchangés, 287 unités et les compteurs 84/72/28. **Ne rouvre pas ces corrections sans nouvelle preuve.** Le chiffre zéro de l'ancienne revue sur les unités partiellement observées est une erreur du script d'audit, corrigée par l'erratum.

## 1. Achever l'inventaire optique et rendre ses conclusions exactes

- Utilise la documentation primaire accessible : [tableau textuel NASA](https://github.com/nasa/HLS-Data-Resources/blob/main/r/HLS_Tutorial.Rmd), section « Quality Filtering », et [algorithmes HLS](https://hls.gsfc.nasa.gov/algorithms/). Consigne source, version/commit si disponible et date de consultation. La signification des bits n'attend plus une lecture humaine du PDF.
- Mesure la qualité des HLS S30 pertinents et complète les HLS L30 nécessaires sur les fenêtres strictes hors développement, via les accès publics/gratuits déjà disponibles. Conserve les recadrages QA, empreintes, géométrie, transformations, instants UTC, masques et fractions locales pour reproduire les résultats. Distingue les refus d'accès des rejets de qualité ; ne lis ni n'affiche les secrets dans les journaux.
- Chaque produit conserve sa propre provenance et son statut. Une qualité HLS L30 peut étayer le produit HLS L30 ; ne la présente pas comme une mesure du QA_PIXEL Landsat C2 non lu. HLS S30 et Sentinel-2 source restent la même acquisition physique pour compter l'indépendance.
- Explicite la politique nuages, ombres, voisinage, neige, eau, aérosols et fill. Justifie le support à 30 m et la comparaison au radar ; le rééchantillonnage ne crée pas de détail. Si une règle scientifique change, amende le protocole avant son nouveau calcul, conserve l'ancienne analyse et ne prétends pas à une préinscription indépendante.
- Corrige les états inconnu/rejeté/acceptable, les intitulés « S2 » utilisés pour Landsat et les contradictions du rapport généré. Calcule une borne confirmée et une borne encore possible avec les qualités inconnues. Ne conclus qu'à l'échelle des catalogues, période et emprise réellement examinés.
- Garde les contraintes : décalages UTC ≤ 3,0 jours, seuils nominaux de qualité, séparation du développement et acquisitions indépendantes. **Ne les assouplis pas pour obtenir trois groupes.** Si trois groupes deviennent admissibles, prépare un nouveau lot et un paquet figé sans aucune annotation inventée. Sinon, livre le déficit exact avec les scènes candidates et les motifs vérifiables.

## 2. Garantir une fin du lanceur même si Windows refuse l'arrêt

Dans `web/scripts/run_e2e.mjs`, le délai global ne doit pas dépendre de `child.on("exit")` pour rendre la main. En cas d'échec d'arrêt, termine le lanceur avec un code non nul, un rapport final, les PID possédés encore vivants et un état de port vérifié ou explicitement inconnu. Ne revendique pas un nettoyage réussi si un enfant survit ; ne tue jamais un processus étranger.

Corrige aussi le test `e2e_guard.test.mjs` qui laisse son processus factice vivant après une assertion échouée. Teste l'orchestration complète avec enfant persistant et arrêt refusé, de manière déterministe et bornée. Vérifie une fois le fonctionnement normal et un vrai parcours E2E après correction ; distingue succès autonome, échec, restriction d'environnement et intervention. La revue a observé 5/6 avec intervention en environnement restreint, puis 6/6 hors restriction.

## 3. Vérifier la séparation d'une évaluation historique et du run courant

Le risque de `surface/packet.py` est détaillé dans la revue, sans reproduction complète. Ajoute un cas synthétique suffisant : ancien paquet figé, réponses liées à ce paquet, nouvelle exécution dont les scènes, la géométrie ou l'éligibilité diffèrent. Une évaluation historique doit conserver ses propres unités, éligibilité, tailles de sondage, géométrie et identifiant ; elle ne doit pas promouvoir implicitement l'étude courante. Si tu confirmes le défaut, corrige-le minimalement et documente le comportement. Aucun fichier d'annotation synthétique ne doit entrer dans le cas réel.

## Livraison et critère de fin

Ne refonds pas le projet. Aucun message externe, achat, nouveau compte, push ou PR n'est demandé. Prends les décisions techniques usuelles ; poursuis les tâches indépendantes si un accès manque. Aucun statut de validation ou de confirmation OCP sans preuve correspondante.

Teste les changements et recalcule les seuls artefacts concernés. Si le contenu du run publié change, conserve le run précédent, publie par le mécanisme prévu, vérifie manifest et reproduction, et compare les résultats. Un simple changement documentaire ne justifie pas un nouveau calcul radar.

Crée `docs/agent-history/<UTC>-technical-closure/` avec `REPORT.md`, `checks.json`, `logs/`, `commands.log`, `COMPARISON.md` et les limites. Donne branche, SHA de départ et des commits disponibles, SHA du code de chaque run, identifiants des paquets, commandes exactes, codes de sortie et interventions. Vérifie les fichiers versionnés nécessaires à la reprise ; signale explicitement tout contrôle non rejoué.

Mets à jour le README et `HUMAN_INPUTS_NEEDED.md` : sépare le travail technique achevé, les accès réellement manquants et les actes humains. Termine par une passation courte indiquant ce qu'un propriétaire doit fournir, à qui et pourquoi. Si les archives examinées restent insuffisantes après des mesures complètes, cette conclusion documentée est un résultat acceptable. Une validation scientifique n'est pas un critère que tu peux fabriquer pour terminer la mission.
