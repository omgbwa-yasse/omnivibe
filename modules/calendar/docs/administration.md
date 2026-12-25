# Agenda — guide d'administration

Destinataire : l'administrateur du module (droit `calendar.admin`) et l'administrateur de l'installation.

## Ordre de configuration recommandé

1. **Fuseau horaire** (P11) : Configuration → Agenda → Général. Il faut un fuseau IANA, par exemple `Africa/Douala` ; laissé vide, c'est le fuseau du serveur. C'est le contrôle bloquant C01.
2. **Heures ouvrées** (P04, P05) : le début doit précéder la fin (C02). Elles servent à l'affichage et au calcul des heures planifiées d'un événement « journée entière » dans le rapport R01.
3. **Catégories** : 6 sont livrées (Réunion, Rendez-vous, Déplacement / mission, Formation, Absence / congé, Cérémonie officielle) ; il en faut au moins une active (C03).
4. **Droits** : attribuer aux postes la matrice de `02-fonctionnalites.md` § 2.7. `calendar.view_private` n'est donné à personne par défaut.
5. **Agenda de l'entité** : Agenda → Gérer les calendriers → Nouveau calendrier → Entité (C04, non bloquant). Puis un agenda par unité si besoin.

L'état de chaque contrôle est affiché dans Configuration → Agenda, avec un lien vers la correction.

## Paramètres

| Code | Réglage | Défaut | Quand le changer |
|------|---------|--------|------------------|
| P01 | Durée par défaut d'un événement | 60 min | Réunions habituellement plus courtes ou plus longues ; chacun peut aussi la régler pour lui |
| P02 | Rappels proposés | 15 min | Ex. 15 min et 1 jour pour les audiences |
| P03 | Premier jour de la semaine | lundi | Dimanche ou samedi selon le pays |
| P04 / P05 | Heures ouvrées | 07:30 – 15:30 | Horaires de l'administration ou de l'entreprise |
| P06 | Vue par défaut | semaine | Liste pour un usage surtout au téléphone |
| P07 | Visibilité par défaut | public | Privé pour une direction où la plupart des rendez-vous sont confidentiels |
| P08 | Chevauchements | avertir | Bloquer quand les doubles réservations posent problème |
| P09 | Participants au plus | 200 | Grandes cérémonies |
| P10 | Durée maximale | 31 jours | Missions longues |
| P11 | Fuseau | serveur | Toujours le régler (C01) |
| P12 | Export iCalendar | oui | Le désactiver si la politique de sécurité interdit la sortie des agendas |
| P13 | Conservation des coordonnées des externes | 365 jours | Selon la politique de protection des données (RG15) |

Une valeur réglée pour l'organisation s'applique à toutes les entités, sauf si une entité la surcharge. Une valeur **imposée** au niveau de l'organisation ne peut pas être surchargée. P01, P02, P03, P06 et P07 sont aussi des préférences personnelles. Chaque changement est journalisé (ancienne et nouvelle valeur).

## Configurations types

| Organisation | Réglages conseillés |
|--------------|---------------------|
| Petite structure (moins de 20 personnes) | Défauts ; un seul agenda d'entité |
| Collectivité territoriale (mairie) | P04 / P05 07:30 – 15:30, P08 avertir, agenda d'entité pour les cérémonies et sessions, un agenda par service |
| Entreprise multi-sites | P11 par entité (un fuseau par pays), P08 bloquer, P07 public, rapports R01 mensuels par site |

## Copier la configuration

Configuration → Agenda → **Exporter (YAML)**, puis **Simuler** et **Importer** dans l'autre entité. Les catégories ne sont pas encore incluses dans l'export.

## Exploitation

- Planifier chaque nuit `python manage.py calendar_anonymise` (RG15).
- Avec le module 5 Notifications, les invitations, réponses, changements d'horaire, retraits et annulations (N01–N05) sont notifiés dans l'application et, si P01 du module 5 est activé, par courriel. Les rappels (N06) restent affichés dans le bandeau de l'Agenda.
