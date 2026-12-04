# Arborescence et usages Airmes

Cette version est produite dans une copie de la version 24. Aucun document de production ni widget déjà publié n'est modifié. Les nouveaux widgets sont sous `widgets/moad-20261204-r25/` ; les deux exports et leurs données privées restent uniquement dans le document Grist et les contrôles locaux.

## Arborescence

Rapprochement par identifiant technique Airmes, conservation des identifiants de lignes Grist pour les nœuds maintenus. Les chemins et les niveaux sont actualisés, y compris les nœuds qui ne sont pas marqués `is_entite` : ils peuvent porter une activité réelle. La nouvelle source ne comporte aucune colonne FINESS.

- 1 168 nœuds courants après exclusion de Socles BFC et Socles OCC, racine comprise.
- 16 nouveaux nœuds métier, dont six nouvelles entités ajoutées dans ESMS, sans FINESS inventé.
- 17 nœuds métier absents du nouvel export ; trois anciennes lignes parasites également retirées de la table courante. Une copie complète de l'ancienne arborescence est conservée dans ARCHIVES_MIGRATION, déjà réservée aux propriétaires.
- Les 73 sites sont conservés, dont les 16 sites manuels sans identifiant Airmes. IME - SESSAD 39 devient DAME 39 ; IME-SESSAD Villeneuve devient DAMSA.
- UEMA, identifiant 10561, est désormais rattaché à CEM Béziers-Sète, sous Pôle inclusif. Ses attributs métier et son FINESS éventuel sont conservés.
- Les identifiants des sites, contacts, demandes, habilitations, réponses et historiques Autodiag ne sont pas recréés. Le catalogue de secours du formulaire d'inscription reflète les nouveaux noms.

Les attributs FINESS et les logiciels des fiches sont conservés. Les projections de l'annuaire et les regroupements FINESS/HAS utilisent les références actualisées. Les anciennes règles ACL restent inchangées.

## Historique des indicateurs ESMS Numérique

Les 1 056 lignes d'indicateurs et leurs valeurs restent intactes. L'ancienne arborescence est ajoutée à leur projection. Le nouveau widget propose un choix d'organisation : automatique, ancienne ou actuelle. En automatique, les mois jusqu'à novembre 2026 et années jusqu'à 2025 utilisent l'organisation précédente ; les mois à partir de décembre 2026 et années à partir de 2026 utilisent l'organisation actuelle. Ce choix est une convention de restitution, pas une reconstruction des mouvements historiques à chaque date. Changer explicitement d'organisation regroupe les mêmes chiffres autrement.

La confirmation propriétaire des rattachements utilise l'organisation actuelle. L'import administratif de la version 24 reste disponible et conserve ses protections contre doublons, anciens exports et conflits. Les widgets des versions précédentes restent immuables.

## Nouvelle page Usages Airmes

Deux navigations : arborescence Airmes complète et Sites — Liste ESMS PH, avec ESMS/services et FINESS disponibles dans le référentiel. UGECAM et sites sont classés alphabétiquement. Les sites sans affectation rapprochée restent visibles ; zéro compte rapproché ne signifie pas absence d'activité.

L'export peut comporter plusieurs lignes par compte, service et profil. Après exclusion des Socles, les affectations identiques sont dédoublonnées. Le compte est l'unité de mesure, sans supposer qu'il correspond à une personne distincte. Les volumes issus de l'export privé ne sont pas publiés dans ce dépôt.

Indicateurs : comptes distincts, dernière connexion dans les 7/30/90 jours à la date de l'export, comptes sans connexion renseignée, répartition par spécialité et par profil. Les profils sont multiples ; leurs totaux peuvent dépasser le nombre de comptes. Les comptes multi-services sont dédoublonnés à chaque niveau, sans addition des sous-totaux.

Les vues mensuelles et annuelles représentent exclusivement la distribution des **dates de dernière connexion**, avec détail par jour ou par mois. Elles ne constituent pas une série de connexions quotidiennes ni des comptes actifs historiques. Les dates postérieures à l'export sont signalées non couvertes, pas assimilées à zéro. La connexion connue est globale au compte ; elle ne prouve pas une connexion dans chaque service où il est affecté. Les compteurs cumulés ne sont pas répartis entre services.

Les chemins sans correspondance exacte avec la nouvelle arborescence restent visibles dans les diagnostics propriétaires. Une UGECAM et un site identifiés par chemin exact peuvent recevoir l'agrégat correspondant, sans attribution arbitraire à un sous-service. Les anciens noms de deux sites renommés sont des alias explicites. Les affectations à la racine restent nationales.

## Données et droits

Trois nouvelles tables, sans pages de données techniques :

- `GristHidden_USAGES_COMPTES` : identifiant technique, spécialité, dernière connexion et compteur cumulé. Propriétaires seulement.
- `GristHidden_USAGES_AFFECTATIONS` : références de comptes, chemins, profils et correspondances. Propriétaires seulement.
- `GristHidden_USAGES_PAGE` : projections agrégées par site, UGECAM et national, sans identifiant de compte, nom, login ni coordonnées. Propriétaires ; lecture seule aux utilisateurs connectés, validés et disposant d'ACCES, selon site principal + responsabilités, siège UGECAM ou DNGU national.

Les noms, prénoms, identifiants de connexion, IP, informations de mot de passe et 2FA du fichier fourni ne sont pas importés. Les profils Airmes ne définissent jamais les droits Grist. Aucune donnée de comptes n'est publiée sur GitHub.

La photographie des comptes est datée et fixe. « Actualiser l'affichage » relit le document ; ce bouton ne télécharge pas un nouvel export Airmes. Une prochaine photographie devra être réintégrée avec recalcul des agrégats. Les véritables connexions par jour et les actions métier nécessitent un journal événementiel approprié.

## Contrôles

Migration et rechargement dans le moteur Python officiel Grist ; intégrité SQLite ; maintien des cellules métier et des anciennes ACL ; références de sites et FINESS ; exclusions et conservation de l'ancienne organisation. Tests PermissionInfo et compilateur ACL officiels : propriétaire, éditeur, lecteur, sites en responsabilité, siège, DNGU, non-validés, anonymes, accès révoqué. Réconciliation de chaque projection aux comptes distincts, spécialités, profils et dates. Tests DOM avec API simulée pour les deux navigations, les périodes et diagnostics, ainsi que les indicateurs existants. Aucun test ni changement dans le document de production.
