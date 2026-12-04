# Import administratif des indicateurs ESMS Numérique

Le volet « Sauvegarde & restauration » comporte une section propriétaire « Importer les indicateurs ESMS Numérique — Airmes ». Elle accepte plusieurs exports `.xlsx`, les analyse localement et présente un bilan avant enregistrement. L’UGECAM et les périodes sont lues dans les cellules, jamais déduites du nom du fichier. Le propriétaire lance ensuite l’import par un second bouton. Les éditeurs n’ont accès ni au volet ni aux tables d’import.

## Identification et périodes

- Reconnaissance normalisée des noms UGECAM et alias explicite IDF → Île-de-France. Une UGECAM inconnue ou ambiguë bloque l’analyse du lot.
- Périodes mensuelles et annuelles complètes identifiées par leurs bornes, sans liste fixe d’années. Pas de cumul des mois pour calculer l’annuel ; pas de somme de services pour produire un total FINESS.
- Clé stable : UGECAM, libellé de périmètre Airmes normalisé, FINESS source, type et bornes de période. Les doublons de FINESS ne fusionnent pas des services différents.
- Les correspondances déjà enregistrées sont conservées lors d’une mise à jour. Les correspondances confirmées sont réutilisées sur les nouvelles périodes du même périmètre source. Les cas incertains restent à confirmer ; les noms génériques ne déclenchent pas de rattachement approximatif.
- Un second périmètre visant le même nœud et la même période est laissé à confirmer au lieu de créer un faux total.
- Socle/Socles BFC et OCC sont exclus. Un FINESS absent ou invalide n’entraîne pas la perte des statistiques ; sa valeur brute est conservée et signalée, sans modifier le référentiel ESMS.

## Import, corrections et historique

Le fichier conserve son empreinte SHA-256, son nom, sa date de production et les lignes sources. Un export plus ancien est ignoré pour les périodes déjà alimentées par un export plus récent. Les conflits de chiffres datés à l’identique bloquent l’analyse. Un fichier identique réimporté ne modifie pas les statistiques et ne duplique pas le journal. Une provenance plus récente peut être enregistrée même si les chiffres n’ont pas changé, pour protéger contre un retour ultérieur à une source plus ancienne.

Les ajouts utilisent les opérations natives Grist AddOrUpdate avec mise à jour désactivée pour éviter de recréer une même clé. L’historique est indexé par empreinte de fichier selon la même méthode. Les mises à jour et l’historique du lot sont transmis dans une seule transaction. Une modification de la base ou des correspondances entre analyse et import impose une nouvelle analyse. Aucune ligne existante n’est supprimée.

Les contrôles portent sur le format, la structure ZIP/XML, les tailles, les CRC, les dates, les types numériques et les indicateurs attendus. Les macros, relations externes de feuille et déclarations XML de type DTD/ENTITY sont refusées. Aucune formule Excel n’est exécutée. Le lecteur OOXML dédié utilise fflate 0.8.3, distribué localement sous licence MIT (licence jointe). Il est indépendant du lecteur historique utilisé par les fonctionnalités de sauvegarde existantes.

## Données et livraison

- Colonne `FINESS_EXPORT_BRUT` ajoutée dans `GristHidden_INDICATEURS_AIRMES`.
- Nouvelle table propriétaire `GristHidden_INDICATEURS_IMPORTS`, sans page technique supplémentaire.
- Projection `GristHidden_INDICATEURS_PAGE` enrichie avec la valeur FINESS source ; elle reste en lecture seule pour les profils validés.
- Nouveaux widgets immuables sous `widgets/moad-20261204-r24/`. Seules les URL des sections d’administration 212 et des indicateurs 287 changent dans la copie livrée. Les widgets déjà publiés ne sont pas modifiés.

Les exports fournis sont intégrés dans la copie issue de la version 23. Les données d’activité, les fichiers Excel et les fixtures ne sont pas publiés dans le dépôt GitHub public ; seuls les widgets, le code générique et cette documentation le sont. Les mises à jour d’indicateurs suivantes peuvent être faites dans le document grâce au nouveau volet.

## Validation

Tests sur les neuf exports réels : lecture XLSX, reconnaissance UGECAM, périodes, maintien des valeurs manquantes ou NC, exclusions, idempotence, traitement des corrections et anciens exports, année future, réutilisation des correspondances, refus des archives non conformes, analyse sans écriture et contrôle de concurrence. Tests du moteur Grist officiel : transaction réelle, projection, rejouabilité sans duplication et permissions des sources/journal. Tests DOM avec API simulée pour le volet et la consultation. Pas de connexion ni de modification du document de production.
