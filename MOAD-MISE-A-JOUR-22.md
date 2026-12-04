# Indicateurs ESMS Numérique

Une nouvelle page affiche les indicateurs agrégés d’un export du DUI Airmes, dans l’arborescence existante. Les services sans FINESS sont conservés dans la navigation. L’absence de tableau pour un service ne signifie ni absence d’activité ni valeur nulle.

## Mensuel et annuel

Deux onglets et deux sélections de périodes indépendantes. Les indicateurs mensuels incluent les numérateurs, dénominateurs et taux fournis par Airmes, ainsi que les informations complémentaires sur les identités et dossiers. L’annuel présente uniquement les dénombrements réellement disponibles dans l’export annuel. Aucune somme des mois ne crée un résultat annuel et aucune moyenne de pourcentages ne produit un taux global.

Les historiques ne montrent que les périodes importées ; les périodes absentes ne deviennent pas des zéros. Zéro, absence de valeur et NC sont distincts.

## Arborescence, FINESS et périmètre

Le nœud Airmes est l’unité de rattachement. Chaque résultat conserve le libellé et le FINESS de l’export, la période, le fichier source, son empreinte SHA-256 et la ligne source.

Un résultat d’un parent peut inclure plusieurs sous-services, portant éventuellement des FINESS différents. Les cartes de synthèse n’utilisent que le résultat fourni pour le nœud sélectionné. Les tableaux par FINESS présentent les différents périmètres sans les additionner. Les services frères ne sont pas supposés disjoints. Un service sans résultat propre conserve sa place dans l’arborescence ; aucune valeur n’est héritée de son parent.

Seuls les libellés exacts et uniques sont rattachés automatiquement. Les noms génériques et les libellés absents de l’arborescence sont conservés à confirmer. Les propositions contextuelles restent non appliquées avant validation propriétaire. Le propriétaire peut confirmer les correspondances ou corriger une correspondance existante depuis la page. Une confirmation met à jour les périodes importées du même libellé et du même FINESS, avec contrôle du périmètre UGECAM et des modifications concurrentes. Elle ne modifie pas les FINESS du référentiel ESMS ni les valeurs importées.

Socle/Socles BFC et OCC sont exclus de l’import et de la navigation, y compris les descendants de ces nœuds si présents dans une arborescence ultérieure. Le fichier ne contenant pas les identifiants Airmes, les correspondances incertaines doivent être vérifiées. Un prochain export comportant l’ID Airmes et le chemin complet permettra un rapprochement plus fiable.

## Données et droits

- `GristHidden_INDICATEURS_AIRMES` : résultats normalisés et provenance, lecture/écriture propriétaire uniquement.
- `GristHidden_INDICATEURS_PAGE` : projection compressée recalculée par le moteur Grist, lecture seule pour les profils validés, propriétaire autorisé.
- Aucune page technique supplémentaire ; seule la page « Indicateurs ESMS Numérique » est ajoutée, liée à la même garde de visibilité que Liste FINESS.
- Les pages existantes, leurs URL et leurs ACL ne sont pas modifiées. Les données existantes sont conservées.

La livraison intègre l’export fourni. Il n’y a pas de connexion automatique à Airmes ni de bouton d’import Excel dans cette première version. Le bouton « Rafraîchir l’affichage » relit les données de Grist ; il ne récupère pas un nouvel export.

## Déploiement et tests

Répertoire immuable : `widgets/moad-20261204-r22/`. Le script `tools/upgrade_moad_r22.py` prend une source Grist, une destination distincte et l’export Excel. L’import ne publie aucune donnée d’activité sur GitHub : seuls le widget et les scripts génériques sont publics. Les fixtures et tests contenant les chiffres de l’export restent privés.

La copie est basée sur la version 21. Ne pas remplacer une production contenant de nouvelles saisies par cette copie historique. Toute migration vers un export récent doit être réalisée sur une nouvelle copie de cette production et vérifiée avant bascule.

Validation : moteur Python officiel Grist pour les tables, les références, les projections et leur recalcul ; moteur de permissions officiel pour les ACL ; tests DOM avec API simulée pour la navigation, les périodes et les confirmations. Aucun accès au document de production n’est requis ni effectué.
