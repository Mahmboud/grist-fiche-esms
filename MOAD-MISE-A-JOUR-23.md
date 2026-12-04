# Offre d’insertion sociale et professionnelle

La nouvelle page propose un annuaire national data·inclusion : recherche par offre, structure, commune, code postal ou SIRET ; filtres département, thématique, public visé, type de service, mode d’accueil et qualité de description. Un accès rapide sélectionne les offres explicitement destinées aux personnes en situation de handicap. Les fiches détaillent les descriptions, les publics, les conditions, les frais, l’éligibilité géographique et les démarches avec des liens vers le producteur.

Les correspondances UGECAM sont obtenues exclusivement par égalité exacte de SIRET avec le catalogue FINESS du document. Aucune correspondance de nom, aucun rattachement métier et aucune modification du référentiel ne sont réalisés. Un SIRET peut correspondre à plusieurs FINESS, tous signalés. L’absence de correspondance ne permet pas de conclure qu’une offre n’appartient pas au Groupe.

## Source et actualisation

Source officielle : https://www.data.gouv.fr/datasets/referentiel-de-loffre-dinsertion-sociale-et-professionnelle-data-inclusion — Plateforme de l’inclusion, Licence Ouverte 2.0, schéma v1. Les fichiers structures et services sont joints par `structure_id`, pas par libellé. Les identifiants source restent distincts : pas de déduplication approximative entre producteurs.

Le collecteur indépendant `tools/insertion/collect.py` télécharge uniquement les ressources publiques. Il n’accède à aucun fichier Grist ni à aucun identifiant applicatif. Il conserve les rares offres sans structure correspondante en signalant l’absence, et refuse une incohérence massive de jointure, des identifiants dupliqués, un volume anormalement faible ou un retour à un millésime antérieur. Les coordonnées nominatives, emails et téléphones ne sont pas repris dans les champs préparés ; les liens des producteurs permettent de consulter les contacts à jour.

Un index compressé sert à rechercher les offres ; les détails sont chargés par département à la demande. Les fichiers sont vérifiés par SHA-256. Les trois derniers instantanés préparés sont conservés. Le pointeur est publié après les fichiers contrôlés. Un fichier altéré est refusé et une actualisation échouée conserve les résultats déjà chargés.

Le workflow `refresh-insertion.yml` vérifie la source chaque jour à 07:15 UTC et publie les fichiers publics sur GitHub Pages. Le bouton « Actualiser les offres » recharge la dernière publication préparée ; il ne déclenche pas l’API privée data·inclusion. Aucun jeton data·inclusion n’est requis pour cette intégration open data. La date affichée est celle des fichiers, distincte de la date de modification de chaque offre.

## Compatibilité et droits

Nouveau répertoire immuable : `widgets/moad-20261204-r23/`. Aucun widget publié n’est réécrit. Une seule page est ajoutée au fichier Grist, liée à `FINESS_ACCES_PAGE`, comme la liste FINESS. La lecture est réservée aux profils validés. Aucun tableau technique ni aucune ACL ne sont ajoutés. Les requêtes externes ne transmettent pas les recherches, les emails ou les rattachements professionnels ; les filtres sont appliqués localement.

La livraison reprend la version 22 et préserve ses données, ses correspondances Airmes et ses pages. Une production contenant des saisies plus récentes doit faire l’objet d’une migration sur un export récent, plutôt qu’un remplacement par cette copie historique.

## Validation

La migration `tools/upgrade_moad_r23.py` vérifie les cellules métier et les métadonnées existantes avant export via le moteur officiel Grist. Les tests privés utilisent les fichiers nationaux téléchargés et une API Grist simulée pour vérifier les filtres, les fiches, la pagination, les correspondances SIRET, l’intégrité des téléchargements et le blocage des comptes non validés. Aucune fixture contenant les données du document n’est publiée dans le dépôt.
