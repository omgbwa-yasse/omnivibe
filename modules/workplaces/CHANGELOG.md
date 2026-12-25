# Changelog — 137 Espaces de travail

## 0.1.1 — 23/12/2026
- Événements `member.joined`, `document.added`, `message.posted` déclarés sur le bus (ils échouaient à la publication).
- Add-on `workplaces_archives` (versement vers 14 Archivage).

## 0.1.0 — 23/12/2026
Première version, reprise de Shelve (17 tables `workplace_*`).

- Catégories et modèles d'espaces (dossiers créés, rôle par défaut, quotas).
- Espaces : privé (sur invitation) ou visible dans l'entité (adhésion sur demande), quotas de membres et de
  stockage, cycle actif → suspendu (lecture seule) → archivé → fermé, archivage automatique après la fin prévue.
- Membres à 5 rôles (propriétaire, administrateur, éditeur, contributeur, lecteur) et droits fins (inviter,
  partager, supprimer), groupes, invitations à durée limitée, demandes d'adhésion, transfert de propriété.
- Dossiers et documents versionnés (empreinte SHA-256), verrou d'édition libéré après P09 heures, dossiers et
  documents restreints avec droits par membre ou groupe, corbeille purgée après P10 jours.
- Liens de partage externes (jeton haché, durée ≤ P06 jours, révocables, compteur), favoris, recherches enregistrées.
- Conversations (canal général créé d'office, discussions de groupe, conversations privées à deux), mentions,
  forum avec sujets verrouillables, actualités publiées, fil d'activité.
- Tableau de bord à 6 indicateurs, commande quotidienne `workplaces_daily`, 19 tests.
