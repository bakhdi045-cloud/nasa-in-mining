# Téléchargement de la série OPERA T154 à Benguerir

**Lot complet et vérifié.** Les 46 dates sont présentes, avec 92 fichiers VV, 92 VH et 92 masques, soit **276 GeoTIFF et 1 190 237 926 octets**. La relecture hors ligne retrouve les 276 empreintes SHA-256 du téléchargement et les tailles et empreintes MD5 attendues par CMR. Les chemins du cache correspondent au manifeste et aucun fichier temporaire ne subsiste. Les 43 sorties du pilote 2025 ont été vérifiées contre son manifeste.

La demande consiste à télécharger les GeoTIFF des [46 dates estivales sélectionnées](../20261118T233153Z-opera-history/tables/priority_summers.csv) de 2020 à 2025. Pour chaque date, la série comprend les deux bursts IW3 de Sentinel‑1A sur l’orbite descendante T154. Chaque burst a trois fichiers, VV, VH et le masque dynamique. [Guide ASF OPERA RTC-S1](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/).

Les fichiers sont rangés dans le cache local `.cache/opera-history-t154/<année>/<date>/` sous leur nom ASF. Le volume annoncé par CMR est de 1 190 237 926 octets. La liste exacte des produits dérive des 92 identifiants de granules de la sélection et des six instantanés du catalogue. Le script vérifie leurs empreintes avant de construire les téléchargements.

L’essai de départ a obtenu les six fichiers de la date test 2020. Le serveur Data Pool a renvoyé HTTP 401 pour les six fichiers de la date test 2023. La reprise a utilisé le service HTTPS Earthdata Cloud d’ASF pour les mêmes clés d’objet indiquées par CMR et les six fichiers ont passé la vérification MD5 annoncée. Le téléchargement du lot privilégie ce service avec les accès Earthdata existants. Le jeton et les URL signées restent hors de la trace.

Le [script de téléchargement](../../../scripts/fetch_opera_history.py) compare la taille et l’empreinte MD5 de chaque fichier au catalogue, enregistre le SHA-256 et contrôle le format GeoTIFF, la grille native UTM 29N à 30 m et le type de chaque bande. Il vérifie aussi que le masque et les deux couches radar d’un même burst ont la même grille. Les fichiers validés sont installés par remplacement du fichier temporaire. Une relance vérifie d’abord les fichiers présents et récupère uniquement ceux qui manquent ou échouent au contrôle.

Ce contrôle porte sur l’intégrité des originaux et leur structure. Le recadrage, l’évaluation des pixels valides par date sur la mine et les témoins, le support temporel commun et les cartes de changement appartiennent à la phase de calcul. Aucun nouveau run scientifique n’est associé au téléchargement.

Travail local sur la branche `feature/technical-closure`, base `c33ae08a6e8a1de5f1273235602f8cefc877763b`. Le dossier de passation et le script restent non commités. Le cache est ignoré par Git. [Manifeste des fichiers](download_manifest.json), [vérifications](checks.json), [journal des commandes](commands.log).
