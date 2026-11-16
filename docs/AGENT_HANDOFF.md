# Trace obligatoire des travaux des agents

Demande du propriétaire, 16 novembre 2026 : chaque agent doit permettre au suivant de retrouver, vérifier et évaluer son travail. Cette règle ne demande aucune publication externe automatique.

## Où laisser la trace

Créer `docs/agent-history/<date-UTC>-<objet>/REPORT.md` et `checks.json`. Un dossier d'audit daté peut remplir le même rôle s'il est lié depuis le README. Ne pas écraser les rapports antérieurs. Garder les journaux utiles et expurgés dans un sous-dossier `logs/` ; les gros jeux de données et caches restent hors Git.

## Contenu minimal du rapport

1. Demande reçue, périmètre et décisions prises ; liens vers le prompt et la revue de départ.
2. Dépôt, branche, SHA de départ, commits de réalisation, SHA du code utilisé pour le calcul et état des modifications non commitées. Si aucun commit n'est possible, le dire et fournir les fichiers modifiés ou un patch. Ne pas inventer le SHA du commit qui contiendra le rapport lui-même.
3. Ce qui est terminé, partiel, reporté ou bloqué ; fichiers importants et raisons des changements. Une liste de fonctionnalités prévues n'est pas un compte rendu d'exécution.
4. Pour chaque contrôle : commande exacte, répertoire de travail, résultat observé, code de sortie, journal, intervention éventuelle. Distinguer `passed`, `failed`, `not_run` et `passed_with_intervention`. Ne pas compter un processus interrompu ou terminé manuellement comme une fermeture autonome réussie.
5. Pour chaque calcul réel : identifiant d'exécution, protocole/configuration et leurs empreintes, entrées et sorties vérifiées, statut publié/non publié, comparaison chiffrée avec l'exécution précédente, causes des écarts. Des tests synthétiques doivent être nommés comme tels.
6. Défauts encore ouverts, limites des preuves, dépendances humaines/externes précises, prochaines actions ordonnées. Aucun statut scientifique ne doit être promu par une simple modification de texte ou de booléen.

`checks.json` contient au minimum `reviewed_commit`, `checks` (command, cwd, status, exit_code, log, notes) et `runs`. Les chemins sont relatifs au dépôt. Aucun jeton, secret, donnée personnelle inutile ou URL d'accès signée ne doit apparaître dans la trace.

## Git et réponse finale

- Produire des commits thématiques si le contexte autorise les commits ; sinon livrer les fichiers et signaler l'état non commité. Ne pas toucher aux modifications étrangères à la tâche.
- Si un push ou une PR est autorisé dans la session, fournir son lien et le SHA distant vérifié. Sinon, la trace locale suffit ; ne pas dire qu'elle est sur GitHub.
- Dans la réponse finale : liens vers le rapport et `checks.json`, branche/SHA disponibles, résultats principaux, limites et emplacement des travaux non commitées. Le prochain agent doit pouvoir démarrer sans disposer de la conversation précédente.

## Exemple minimal de checks.json

```json
{
  "reviewed_commit": "SHA effectivement vérifié",
  "checks": [
    {"command": "commande réellement lancée", "cwd": ".", "status": "passed", "exit_code": 0, "log": "logs/test.log", "notes": "preuve observée"}
  ],
  "runs": [
    {"id": "identifiant réel", "published": false, "code_commit": "SHA du code", "comparison": "résultat mesuré"}
  ]
}
```
