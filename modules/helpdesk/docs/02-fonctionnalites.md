# 134 Helpdesk — Étape 2 : fonctionnalités

| Code | Fonctionnalité | MoSCoW |
|------|----------------|--------|
| F01 | Ouvrir un ticket (incident ou demande, catégorie, impact, urgence, équipement concerné) | Doit |
| F02 | Affecter à une équipe et un agent | Doit |
| F03 | Prendre en charge, commenter (public / interne), première réponse | Doit |
| F04 | Mettre en attente de l'utilisateur, reprendre | Doit |
| F05 | Résoudre (résolution obligatoire) | Doit |
| F06 | Clôturer (déclarant ou automatique après P03 jours), noter la satisfaction | Doit |
| F07 | Rouvrir dans le délai P04 | Doit |
| F08 | Annuler avec motif | Doit |
| F09 | Délais SLA : échéances de réponse et de résolution, suspension pendant l'attente, dépassement | Doit |
| F10 | Inventaire des équipements (étiquette, type, détenteur, garantie, statut) | Doit |
| F11 | Attribuer, restituer, envoyer en réparation, réformer un équipement | Doit |
| F12 | Logiciels et licences, attribution des postes | Doit |
| F13 | Alertes d'échéance de licence et de garantie | Devrait |
| F14 | Rapports R01–R05 | Doit |

## Fiches principales

### F01 — Ouvrir un ticket
Tout utilisateur avec `helpdesk.submit`. Champs : type, titre, description, catégorie, impact et urgence (bas, moyen, haut), équipement (parmi ceux qu'il détient ou tout équipement si agent). Priorité calculée (RG03). Numéro P01. Équipe = équipe par défaut de la catégorie. Échéances calculées (RG04). Événement `helpdesk.ticket_created`, notification N01 aux agents de l'équipe.
- Étant donné une catégorie « Matériel » à délai de résolution 8 h en priorité haute, quand un ticket haut est créé à 9 h, alors l'échéance de résolution est 17 h.

### F02 — Affecter
`helpdesk.assign`. Agent membre de l'entité ; équipe de l'entité. État → Affecté. N02 à l'agent. P07 : tâche (12) pour l'agent.

### F03 — Prendre en charge, commenter
L'agent démarre (→ En cours) ; le premier commentaire public d'un agent ou la prise en charge fixe `first_response_at` (RG05). Commentaire interne : invisible au déclarant (RG06). Commentaire du déclarant sur un ticket en attente → reprise automatique (RG07).

### F04 — Attente
En attente de l'utilisateur : le temps passé en attente prolonge l'échéance de résolution (RG08).

### F05 — Résoudre
Texte de résolution obligatoire ; N03 au déclarant.

### F06 — Clôturer
Le déclarant confirme et note (1 à 5, si P08) ; sinon clôture automatique P03 jours après la résolution (tâche quotidienne).

### F07 — Rouvrir
Le déclarant ou un agent, depuis Résolu, ou depuis Clos dans les P04 jours ; motif obligatoire ; compteur de réouvertures.

### F10 / F11 — Parc
Étiquette P02 (`{TYPE}` = préfixe du type). Attribuer à un utilisateur (statut Attribué, historique daté), restituer (En stock), en réparation, réformer (motif ; refusé si des licences y sont encore attribuées, RG10).

### F12 — Licences
Licence : logiciel, type (par utilisateur, par appareil, site), nombre de postes, coût, début, fin, clé (sensible). Attribution d'un poste à un utilisateur ou un équipement selon le type (RG11) ; refus si tous les postes sont pris (RG12) sauf licence de site ; libération datée.

## Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro sans trou, annuel | P01 |
| RG02 | Étiquette d'équipement unique par entité | P02 |
| RG03 | Priorité = matrice impact × urgence : haut+haut → critique ; un haut → haute ; deux moyens → moyenne ; sinon basse | — |
| RG04 | Échéances = création + délais de la règle SLA (catégorie × priorité, à défaut règle générale de la priorité) | — |
| RG05 | Première réponse = premier commentaire public d'un agent ou prise en charge | — |
| RG06 | Commentaires internes invisibles du déclarant (API et interface) | — |
| RG07 | Réponse du déclarant pendant l'attente → En cours | — |
| RG08 | Temps d'attente ajouté à l'échéance de résolution | — |
| RG09 | Clôture automatique P03 jours après résolution ; réouverture possible P04 jours après clôture | P03, P04 |
| RG10 | Réforme refusée si une licence est attribuée à l'équipement | — |
| RG11 | Licence par utilisateur → poste à un utilisateur ; par appareil → à un équipement | — |
| RG12 | Postes attribués ≤ postes acquis (sauf licence de site) | — |
| RG13 | Un équipement n'a qu'un détenteur à la fois | — |

## Notifications

| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | helpdesk.ticket_created | Membres de l'équipe |
| N02 | helpdesk.ticket_assigned | Agent |
| N03 | helpdesk.ticket_resolved | Déclarant |
| N04 | helpdesk.comment_added (public, par un agent) | Déclarant ; par le déclarant → agent |
| N05 | helpdesk.license_expiring (tâche quotidienne, P06 jours avant) | Gestionnaires des licences |

## Rapports

| Code | Indicateur | Formule |
|------|------------|---------|
| R01 | Tickets ouverts par état, priorité, équipe ; en dépassement | état ∉ {résolu, clos, annulé} ; échéance < maintenant |
| R02 | Respect des délais | tickets résolus dans la période avec résolution ≤ échéance / tickets résolus |
| R03 | Délai moyen de première réponse et de résolution (heures) | moyennes sur la période |
| R04 | Conformité des licences | par licence : postes acquis, utilisés, disponibles, expirée |
| R05 | Satisfaction moyenne | moyenne des notes de la période |

## Droits par défaut

| Action | Employé | Agent | Responsable support | Gestionnaire du parc | Admin |
|--------|---------|-------|---------------------|----------------------|-------|
| `submit` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `view` (tickets de l'équipe) | — | ✓ (unité) | ✓ | — | ✓ |
| `handle` (traiter, commenter en interne, résoudre) | — | ✓ | ✓ | — | ✓ |
| `assign` | — | — | ✓ | — | ✓ |
| `manage_assets` | — | — | — | ✓ | ✓ |
| `manage_licenses` (dont clés) | — | — | — | ✓ | ✓ |
| `report` | — | — | ✓ | ✓ | ✓ |
| `admin` | — | — | — | — | ✓ |

Le déclarant voit toujours ses propres tickets et ses propres équipements.
