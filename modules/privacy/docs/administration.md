# Guide d'administration — Protection des données personnelles (125)

## Ordre de configuration recommandé
1. Activer le module (`privacy` dans `OMNI_ENABLED_MODULES`), lancer `migrate` puis `python manage.py privacy_defaults` : 16 catégories de données sont créées, dont 8 sensibles. La commande est idempotente.
2. Désigner le **délégué à la protection des données (DPO)** : donner `privacy.manage` (et `privacy.report`) à son poste. Le contrôle C01 le vérifie.
3. Donner `privacy.handle` aux correspondants qui traiteront des demandes ; `privacy.view` aux propriétaires de traitements et à la direction ; `privacy.declare` à **tous les salariés**, pour qu'ils puissent signaler une violation.
4. Renseigner le nom de l'autorité de contrôle (P08) et ajuster les délais si la loi locale diffère du RGPD.
5. Planifier `python manage.py privacy_daily` toutes les heures (le délai de 72 h se compte en heures).
6. Décrire puis activer les traitements (contrôle C04).

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.request_pattern` | `DDP-{YYYY}-{SEQ:4}` | Numéro des demandes ; verrouillé après la première |
| P02 | `numbering.breach_pattern` | `VIO-{YYYY}-{SEQ:3}` | Numéro des violations |
| P03 | `requests.response_days` | 30 | Délai de réponse, en jours calendaires |
| P04 | `requests.extension_days` | 60 | Prolongation maximale (une seule, motivée) |
| P05 | `breaches.notify_hours` | 72 | Délai de notification de l'autorité depuis la découverte |
| P06 | `registry.review_months` | 12 | Périodicité de revue d'un traitement actif |
| P07 | `requests.reminder_days` | `7,2` | Rappels avant l'échéance d'une demande |
| P08 | `authority.name` | (vide) | Autorité de contrôle affichée (CNIL, CDP au Sénégal, ARTCI en Côte d'Ivoire…) |
| P09 | `requests.retention_months` | 36 | Après ce délai, l'identité des demandeurs des demandes closes est effacée |
| P10 | `numbering.processing_pattern` | `TRT-{SEQ:4}` | Numéro des traitements, sans remise à zéro |

## Données de référence
Catégories de données (`/privacy/settings`) : code, libellés français et anglais, case **sensible** (une catégorie sensible impose une AIPD validée avant activation), case active. Une catégorie utilisée se désactive, elle ne se supprime pas.

## Contrôles « module configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Un DPO est désigné | Non |
| C02 | Gabarits de numérotation valides | Oui |
| C03 | Catégories de données définies | Oui |
| C04 | Le registre est commencé | Non |

## Confidentialité
L'identité des demandeurs n'est visible que du DPO et de la personne chargée de la demande. Les notifications n'en contiennent jamais. Une violation n'est visible que du DPO et de son déclarant. La recherche des données d'une personne (F07) interroge les modules qui s'inscrivent au point d'extension `personal_data_finders` (Contacts et comptes utilisateurs livrés) et reste limitée à l'entité.
