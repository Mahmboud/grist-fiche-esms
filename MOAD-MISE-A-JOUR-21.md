# Résultats HAS : analyse par item

La page « Résultats évaluation HAS » propose deux onglets : la liste des établissements existante et une analyse par item avec moyennes par UGECAM.

72 items sont sélectionnables : 3 chapitres, 9 thématiques, 42 objectifs et 18 critères impératifs. Les libellés des objectifs proviennent du dictionnaire officiel HAS déjà téléchargé avec la version 18. Le graphique classe les UGECAM par ordre alphabétique ; un clic affiche les démarches et FINESS utilisés. Les filtres communs et la sélection sont conservés au rafraîchissement.

## Calcul

- Cotations harmonisées du fichier HAS `open_data_par_essms` ; aucune substitution par les cotations des rapports anciens.
- Dernière évaluation disponible par FINESS, comme dans la liste existante.
- Moyenne arithmétique, une démarche `eval_code` par UGECAM dans le périmètre filtré. Une évaluation regroupant plusieurs FINESS ne reçoit pas de poids supplémentaire.
- Absence, valeur non numérique, NC explicite du critère 3.6.2 : exclues. Zéro numérique conservé.
- Si une même démarche présente plusieurs valeurs différentes pour un item, elle est exclue et signalée, sans arbitrage silencieux.
- Les effectifs retenus, les démarches sans cotation et la couverture FINESS sont affichés. Pas de note globale ni de conversion des niveaux A–D en moyenne.
- Il s’agit d’un indicateur descriptif local, pas d’une note officielle HAS ni d’un classement. La fiche de détail conserve ses cotations du rapport, avec une explication de la différence de source.

## Livraison et compatibilité

Nouveau répertoire immuable : `widgets/moad-20261203-r21/`. Tous les widgets déjà publiés sont conservés. Le fichier Grist est une copie de la version 20 ; seule l’URL de la section 280 change. Aucun ajout de table ou de colonne, aucune modification des données métier, des réponses ou des ACL. Le bouton d’actualisation HAS conserve son fonctionnement et son accès propriétaire.

Ne pas remplacer une production contenant de nouvelles saisies par cette copie historique. Pour y appliquer uniquement l’interface, conserver le document de production et changer l’URL du widget HAS vers la nouvelle URL après recette, sans remplacer ses données.

## Validation

`python3 tools/build_moad_r21.py <source.grist> <nouvelle-copie.grist>` compare toutes les tables et contrôle l’intégrité SQLite. `node tools/test_moad_r21.cjs` vérifie les calculs, les doublons, les valeurs absentes, les filtres, les sélections et la garde d’accès dans un DOM avec API simulée. La fixture privée provient du fichier livré chargé dans le moteur Grist officiel. Aucun fichier Grist ni aucune fixture privée ne doit être publié dans ce dépôt public.

Source méthodologique : https://www.data.gouv.fr/datasets/resultats-devaluation-des-etablissements-et-services-sociaux-et-medico-sociaux-essms
