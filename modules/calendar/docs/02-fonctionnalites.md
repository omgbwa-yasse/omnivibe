# 10 Calendrier — Étape 2 : spécification fonctionnelle détaillée

Statut : **validé** (29/11/2026, « finalise »). Références : `01-cadrage.md` (validé), `04-activites.md`, `05-etats.md`.
Identifiants stables : `F` fonctionnalité, `RG` règle de gestion, `P` paramètre (voir `03-configuration.md`), `N` notification, `R` rapport, `A` activité.

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | Sous-fonctionnalités | MoSCoW | Cible |
|------|----------------|----------------------|--------|-------|
| F01 | Gérer les calendriers | F01.1 calendrier personnel créé automatiquement ; F01.2 calendrier d'unité ; F01.3 calendrier d'entité ; F01.4 désactiver / réactiver | Doit | MVP |
| F02 | Créer un événement | F02.1 saisie complète ; F02.2 création rapide depuis un créneau ; F02.3 journée entière ; F02.4 catégorie | Doit | MVP |
| F03 | Détecter les chevauchements | F03.1 conflits de l'organisateur ; F03.2 conflits des participants internes ; F03.3 politique avertir / bloquer (P08) | Doit | MVP |
| F04 | Inviter et répondre | F04.1 participants internes ; F04.2 participants externes en texte ; F04.3 réponse accepter / refuser / provisoire ; F04.4 commentaire de réponse | Doit | MVP |
| F05 | Modifier un événement | F05.1 champs ; F05.2 confirmer un provisoire ; F05.3 ajouter / retirer des participants ; F05.4 réponses remises à « invité » si l'horaire change (RG09) | Doit | MVP |
| F06 | Annuler un événement | F06.1 motif obligatoire ; F06.2 participants informés | Doit | MVP |
| F07 | Consulter les agendas | F07.1 vues jour, semaine, mois, liste ; F07.2 « Mon agenda » ; F07.3 agenda d'unité et d'entité ; F07.4 superposition de calendriers ; F07.5 filtres | Doit | MVP |
| F08 | Rappels | F08.1 délais par défaut (P02) ; F08.2 délais par événement et par personne ; F08.3 rappels dus et acquittement | Doit | MVP |
| F09 | Confidentialité | F09.1 événement privé (« occupé ») ; F09.2 visibilité par défaut (P07) | Doit | MVP |
| F10 | Historique | F10.1 journal des modifications champ par champ ; F10.2 historique des réponses | Doit | MVP |
| F11 | Export iCalendar | F11.1 fichier `.ics` d'un événement ; F11.2 export d'une période | Devrait | MVP |
| F12 | Disponibilités | Afficher libre / occupé de plusieurs personnes avant d'inviter | Pourrait | Version suivante |
| F13 | Récurrence | Quotidienne, hebdomadaire, mensuelle, exceptions | Ne fera pas (MVP) | Add-on `calendar_recurrence` |
| F14 | Synchronisation | Google Calendar, Outlook (OAuth, bidirectionnelle) | Ne fera pas (MVP) | Add-on `calendar_sync` |
| F15 | Salles et ressources | Réservation, conflit bloquant | Ne fera pas (MVP) | Add-on `calendar_rooms` |
| F16 | Visioconférence | Lien généré (Teams, Meet, Jitsi) | Ne fera pas (MVP) | Add-on `calendar_video` |

## 2.2 Grille des fonctionnalités standard

Deux objets métier : **Événement** (`Event`) et **Calendrier** (`Calendar`). Les participants (`EventParticipant`) et les rappels (`Reminder`) sont des sous-objets de l'événement.

| # | Fonctionnalité | Événement | Calendrier |
|---|----------------|-----------|------------|
| S01 | Création | Oui : titre, calendrier, début, fin obligatoires ; durée par défaut P01 ; visibilité P07 ; création rapide en cliquant un créneau (F02.2) | Oui : nom, type, propriétaire, couleur ; personnel créé automatiquement (RG01) |
| S02 | Modification | Oui : organisateur ou `change_event` ; tout verrouillé après annulation ; horaire non modifiable une fois l'événement terminé (RG10) | Oui : nom, couleur, visibilité ; type et propriétaire verrouillés |
| S03 | Duplication | Oui : copie titre, description, lieu, durée, participants, catégorie ; dates à ressaisir ; réponses remises à « invité » | Non : un calendrier de plus se crée |
| S04 | Archivage | Non : les événements passés restent visibles ; filtrage par période | Oui : désactivation (F01.4), exclu des listes par défaut |
| S05 | Suppression | Interdite : annulation avec motif (RG08) | Interdite : désactivation |
| S06 | Numérotation | Non : un événement n'a pas de valeur légale ; identifiant UUID | Non |
| S07 | Vues de liste | Vues jour, semaine, mois, liste (F07) ; regroupement par calendrier ; filtres catégorie, état, « où je suis invité » | Liste des calendriers avec type, propriétaire, état |
| S08 | Vues enregistrées | Paramétrable : vue par défaut par personne (P06) ; calendriers superposés mémorisés par personne | Non |
| S09 | Recherche | Titre, lieu, participants ; recherche globale (122) quand elle existera, filtrée par droits et visibilité | Nom |
| S10 | Actions groupées | Non en MVP (pas de besoin identifié) | Non |
| S11 | Import | Add-on : import `.ics` livré avec `calendar_sync` | Non |
| S12 | Export | Oui : `.ics` (F11) ; CSV de la liste ; événements privés exportés en « occupé » pour les tiers | Non |
| S13 | Pièces jointes | Add-on : via 14 Archivage (ordre du jour, compte rendu), si installé et configuré | Non |
| S14 | Discussion | Non en MVP : le commentaire de réponse (F04.4) suffit | Non |
| S15 | Historique | Oui : journal d'audit (module 6) champ par champ, réponses comprises (F10) | Oui : création, changements, désactivation |
| S16 | Activités et rappels | Oui : rappels (F08) ; tâches liées par l'add-on 12 Tâches plus tard | Non |
| S17 | Notifications | Oui : matrice 2.5 | Non |
| S18 | Impression | Oui : vue semaine et liste imprimables (CSS d'impression) ; pas de modèle PDF (121) en MVP | Non |
| S19 | Étiquettes et catégories | Oui : liste de valeurs « Catégories d'événement » avec couleur (3.2) | Couleur |
| S20 | Champs personnalisés | Add-on : Omni Studio (81) quand il existera | Non |
| S21 | Validation / approbation | Non : un événement n'est pas soumis à approbation ; Workflows (16) pourra le faire pour les salles | Non |
| S22 | Multi-entité | Cloisonné par entité ; pas de partage inter-entités en MVP | Cloisonné par entité |
| S23 | Multi-devise / multilingue | Pas de montant ; contenus saisis dans la langue de l'utilisateur ; libellés des catégories multilingues | Libellés multilingues non requis |
| S24 | Portail externe | Non : les externes reçoivent un `.ics` envoyé à la main en MVP ; invitation par email avec module 5 | Non |
| S25 | Rapports | Oui : R01, R02 (2.6) | Non |
| S26 | Tâches planifiées | Non en MVP : rappels calculés à la lecture (RG12) ; tâche `send_reminders` avec le module 5 | Non |
| S27 | API et webhooks | Oui : REST complète ; événements `calendar.*` sur le bus | Oui |
| S28 | Outils MCP | Lecture : `list_my_events`, `find_free_slots` ; écriture : `create_event`, `answer_invitation` ; l'annulation reste humaine | Lecture : `list_calendars` |
| S29 | Données personnelles | Participants, lieux et descriptions sont personnels : export pour une demande d'accès (125), anonymisation des externes après P13 jours | Non |
| S30 | Hors-ligne | Non : pas d'usage terrain identifié | Non |
| S31 | Accessibilité | Grilles navigables au clavier (flèches, Entrée), événements annoncés aux lecteurs d'écran, couleur jamais seule porteuse d'information | Idem |

## 2.3 Fiches détaillées

### F01 — Gérer les calendriers

**Objectif** : donner à chaque personne, unité et entité un agenda partagé selon ses besoins.
**Acteurs** : tout agent (personnel, automatique) ; gestionnaire de calendrier `calendar.manage_calendar` (unité, entité).
**Priorité** : Doit — MVP. **Activités** : A14, A15.

**Déroulement nominal**
1. À la première ouverture de l'agenda, le système crée le calendrier personnel de l'utilisateur dans l'entité courante (RG01).
2. Le gestionnaire ouvre « Calendriers », choisit « Nouveau calendrier ».
3. Il choisit le type (unité ou entité), l'unité le cas échéant, le nom, la couleur et la visibilité (membres de l'unité / toute l'entité).
4. Il valide ; le calendrier apparaît dans la liste des agendas superposables des personnes qui y ont accès.

**Variantes et exceptions**
- 3a. Un calendrier d'entité existe déjà → refus « L'entité a déjà un calendrier » (RG02).
- 3b. Unité d'une autre entité → refus.
- 4a. Désactivation avec des événements à venir → refus « Déplacez ou annulez d'abord les événements à venir » (RG03).

**Règles** : RG01, RG02, RG03. **Données** : Calendar.kind, owner_user, owner_unit, name, color, visibility, is_active.
**Écrans** : liste des calendriers, formulaire calendrier. **Notifications** : aucune. **Paramètres** : —.
**Événement** : `calendar.calendar_created`. **Droits** : `calendar.manage_calendar`.

**Critères d'acceptation**
- Étant donné un agent sans calendrier, quand il ouvre son agenda, alors un calendrier personnel actif à son nom est créé une seule fois.
- Étant donné une entité qui a un calendrier d'entité, quand on en crée un second, alors la création est refusée.
- Étant donné un calendrier d'unité avec un événement à venir, quand on le désactive, alors l'action est refusée avec un message.

### F02 — Créer un événement

**Objectif** : planifier une réunion, un rendez-vous ou une absence dans un calendrier.
**Acteurs** : organisateur (`calendar.add_event` sur le calendrier visé).
**Priorité** : Doit — MVP. **Activités** : A01, A02, A04. **Déclencheur** : bouton « Nouvel événement » ou clic sur un créneau libre.
**Préconditions** : le calendrier visé est actif et l'utilisateur peut y écrire (RG04).

**Déroulement nominal**
1. L'utilisateur choisit un créneau ; le formulaire s'ouvre avec début = créneau, fin = début + P01 minutes, visibilité = P07, calendrier = son calendrier personnel.
2. Il saisit le titre (200 caractères), et en option : lieu (200), description (5 000), catégorie, journée entière, état (provisoire / confirmé).
3. Il ajoute des participants (F04) et des rappels (F08, pré-remplis par P02).
4. Le système vérifie les chevauchements (F03) et les affiche sous le formulaire.
5. Il valide ; l'événement est enregistré dans le fuseau de l'entité (P11), stocké en UTC.

**Variantes et exceptions**
- 2a. Journée entière : début 00:00 du premier jour, fin 00:00 du lendemain du dernier jour (borne exclue, comme en iCalendar), heures masquées ; l'événement s'affiche en bandeau.
- 2b. Fin ≤ début → refus « La fin doit être après le début » (RG05).
- 2c. Durée > P10 jours → refus (RG06).
- 2d. Créneau hors heures ouvrées (P04, P05) → avertissement non bloquant.
- 4a. Chevauchement et P08 = « bloquer » → refus listant les conflits.

**Règles** : RG04, RG05, RG06, RG07, RG11. **Données** : Event.*. **Écrans** : agenda (création rapide), formulaire événement.
**Notifications** : N01 (invitation). **Paramètres** : P01, P02, P04, P05, P07, P08, P10, P11.
**Événement** : `calendar.event_created`. **Droits** : `calendar.add_event`.

**Critères d'acceptation**
- Étant donné P01 = 60, quand on clique le créneau 10:00, alors le formulaire propose 10:00–11:00.
- Étant donné une fin antérieure au début, quand on valide, alors l'enregistrement est refusé sur le champ « fin ».
- Étant donné P11 = Africa/Douala, quand on crée un événement à 09:00, alors il est stocké à 08:00 UTC et affiché à 09:00.
- Étant donné un calendrier d'unité dont l'agent n'est pas membre, quand il y crée un événement, alors l'action est refusée.

### F03 — Détecter les chevauchements

**Objectif** : éviter les doubles réservations d'une personne.
**Acteurs** : système. **Priorité** : Doit — MVP. **Activités** : A02, A08.

**Déroulement nominal**
1. À la saisie et à la modification, le système cherche, pour l'organisateur et chaque participant interne, les événements non annulés qui recouvrent le créneau (RG07).
2. Il affiche la liste : personne, titre (ou « Occupé » si privé et non visible), horaire.
3. Selon P08 : « avertir » → l'enregistrement reste possible ; « bloquer » → refus.

**Variantes** : 1a. Les participants qui ont refusé l'autre événement ne sont pas en conflit. 1b. Un événement « journée entière » de catégorie « Congé » est toujours un conflit.
**Règles** : RG07. **Paramètres** : P08. **Écrans** : formulaire événement (encart « Conflits »). **Droits** : aucun en plus ; la confidentialité (RG13) s'applique au contenu affiché.

**Critères d'acceptation**
- Étant donné un participant déjà pris de 10:00 à 11:00, quand on l'invite de 10:30 à 11:30, alors le conflit est affiché.
- Étant donné P08 = bloquer et un conflit, quand on valide, alors l'enregistrement est refusé.
- Étant donné un conflit sur un événement privé d'un collègue, alors seul « Occupé » est affiché.

### F04 — Inviter et répondre

**Objectif** : réunir des personnes et connaître leur présence.
**Acteurs** : organisateur (invite) ; participant (répond). **Priorité** : Doit — MVP. **Activités** : A03, A05, A06, A07.

**Déroulement nominal**
1. L'organisateur ajoute des participants internes (comptes actifs de l'entité, recherche par nom) et, en option, des externes (nom et email en texte).
2. Chaque participant interne reçoit N01 et voit l'invitation dans « Mon agenda » (état « Invité »).
3. Il ouvre l'événement et répond Accepter, Refuser ou Provisoire, avec un commentaire facultatif (500 caractères).
4. L'organisateur voit le décompte des réponses et reçoit N02.

**Variantes et exceptions**
- 1a. Plus de P09 participants → refus (RG14).
- 1b. Compte inactif ou d'une autre entité → refus.
- 3a. L'événement a commencé → réponse refusée « L'événement a commencé » (RG10).
- 3b. L'événement est annulé → affichage de l'annulation, pas de réponse possible.
- 3c. Un non-invité tente de répondre → refus.

**Règles** : RG09, RG10, RG14. **Données** : EventParticipant.user, external_name, external_email, response, comment, answered_at.
**Écrans** : fiche événement (bloc participants), « Mon agenda » (invitations en attente). **Notifications** : N01, N02.
**Paramètres** : P09. **Événement** : `calendar.invitation_answered`. **Droits** : être invité ; inviter = droit de modifier l'événement.

**Critères d'acceptation**
- Étant donné un invité, quand il accepte avant le début, alors sa réponse vaut « Accepté » et l'organisateur reçoit N02.
- Étant donné un événement commencé, quand un invité répond, alors la réponse est refusée.
- Étant donné un utilisateur non invité, quand il répond, alors l'action est refusée.

### F05 — Modifier un événement

**Objectif** : corriger ou déplacer un événement en tenant les participants informés.
**Acteurs** : organisateur ; porteur de `calendar.change_event`. **Priorité** : Doit — MVP. **Activités** : A08, A10.

**Déroulement nominal**
1. L'utilisateur ouvre l'événement, choisit « Modifier ».
2. Il change titre, lieu, description, catégorie, horaire, visibilité, participants ou rappels.
3. Les conflits sont revérifiés (F03).
4. Il valide ; chaque changement est journalisé champ par champ.

**Variantes et exceptions**
- 2a. Changement d'horaire → les réponses « Accepté » et « Provisoire » repassent à « Invité » et les participants reçoivent N03 (RG09).
- 2b. Participant retiré → il reçoit N04 et l'événement disparaît de son agenda.
- 2c. Provisoire → Confirmé (transition « confirmer »).
- 2d. Événement terminé → seuls description et catégorie restent modifiables (RG10).
- 2e. Événement annulé → aucune modification (RG08).

**Règles** : RG08, RG09, RG10. **Notifications** : N03, N04. **Événement** : `calendar.event_updated`. **Droits** : organisateur ou `calendar.change_event`.

**Critères d'acceptation**
- Étant donné un participant qui a accepté, quand l'horaire change, alors sa réponse redevient « Invité » et il reçoit N03.
- Étant donné un événement annulé, quand on le modifie, alors l'action est refusée (409).
- Étant donné un agent qui n'est ni organisateur ni porteur du droit, quand il modifie, alors l'action est refusée (403).

### F06 — Annuler un événement

**Objectif** : retirer un événement sans perdre sa trace.
**Acteurs** : organisateur ; porteur de `calendar.cancel_event`. **Priorité** : Doit — MVP. **Activité** : A09.

**Déroulement nominal**
1. L'utilisateur choisit « Annuler l'événement ».
2. Il saisit un motif (500 caractères, obligatoire).
3. L'événement passe à « Annulé », reste visible barré dans les agendas ; les participants reçoivent N05.

**Variantes** : 2a. Motif vide → refus. 3a. Déjà annulé → refus (409).
**Règles** : RG08. **Notifications** : N05. **Événement** : `calendar.event_cancelled`. **Droits** : organisateur ou `calendar.cancel_event`.

**Critères d'acceptation**
- Étant donné un événement confirmé, quand l'organisateur l'annule avec un motif, alors il passe à « Annulé », reste consultable et les participants reçoivent N05.
- Étant donné un motif vide, alors l'annulation est refusée.

### F07 — Consulter les agendas

**Objectif** : voir en un coup d'œil ses engagements et ceux de son équipe.
**Acteurs** : tout porteur de `calendar.view_event`. **Priorité** : Doit — MVP. **Activités** : A11, A12.

**Déroulement nominal**
1. L'utilisateur ouvre « Agenda » ; la vue par défaut (P06) s'affiche sur la semaine courante, qui commence le jour P03.
2. Il superpose ses calendriers visibles (personnel, unités, entité) ; chaque calendrier a sa couleur.
3. Il navigue (précédent, suivant, aujourd'hui), change de vue (jour, semaine, mois, liste) et filtre (catégorie, état, « où je suis invité »).
4. Il ouvre un événement pour voir le détail (A07).

**Variantes** : 2a. Événement privé d'un tiers → bloc « Occupé » sans titre (RG13). 3a. Téléphone → vue liste par défaut. 3b. Événements annulés masqués sauf filtre « Afficher les annulés ».
**Règles** : RG12, RG13. **Paramètres** : P03, P04, P05, P06. **Écrans** : agenda (jour, semaine, mois, liste).
**Droits** : `calendar.view_event`, visibilité du calendrier.

**Critères d'acceptation**
- Étant donné P03 = lundi, quand on ouvre la vue semaine, alors la première colonne est lundi.
- Étant donné un événement privé d'un collègue, quand on regarde l'agenda d'unité, alors on voit « Occupé » sur le créneau, sans titre ni lieu.
- Étant donné un agent d'une autre entité, alors aucun événement de l'entité n'est visible.

### F08 — Rappels

**Objectif** : ne pas oublier un événement.
**Acteurs** : chaque participant et l'organisateur. **Priorité** : Doit — MVP. **Activité** : A13.

**Déroulement nominal**
1. À la création, les rappels P02 sont proposés (ex. 15 min).
2. Chaque personne peut ajouter ou retirer ses propres rappels sur un événement (au plus 5).
3. À l'ouverture d'Omni, le bandeau « Rappels » affiche les rappels dus : (début − délai) ≤ maintenant < fin, non acquittés (RG12).
4. L'utilisateur acquitte un rappel ; il disparaît pour lui seul.

**Variantes** : 3a. Événement annulé → rappels non affichés. 3b. Module 5 installé → N06 envoyé par email/SMS à l'heure du rappel (tâche `send_reminders`).
**Règles** : RG12. **Paramètres** : P02. **Notifications** : N06. **Écrans** : bandeau des rappels, fiche événement (mes rappels).

**Critères d'acceptation**
- Étant donné un rappel de 15 min sur un événement à 10:00, quand l'utilisateur ouvre Omni à 09:50, alors le rappel est affiché ; à 09:40, il ne l'est pas.
- Étant donné un rappel acquitté, alors il n'est plus affiché pour cet utilisateur mais l'est encore pour les autres.

### F09 — Confidentialité

**Objectif** : protéger les rendez-vous personnels ou sensibles.
**Priorité** : Doit — MVP. **Règle** : RG13. **Paramètre** : P07.

**Déroulement** : l'organisateur coche « Privé ». Les tiers voient le créneau « Occupé » dans les vues, les conflits et les exports ; le titre, le lieu, la description et les participants sont masqués par l'API, pas seulement par l'écran.

**Critères d'acceptation**
- Étant donné un événement privé, quand un tiers appelle l'API de détail, alors titre, lieu, description et participants sont absents de la réponse.
- Étant donné un participant invité à un événement privé, alors il voit le détail.

### F10 — Historique

**Objectif** : savoir qui a changé quoi et quand. **Priorité** : Doit — MVP.
**Déroulement** : la fiche événement affiche l'historique : création, chaque champ modifié (ancien → nouveau), réponses, annulation et motif. Données issues du journal d'audit (module 6).
**Critères d'acceptation** : étant donné un horaire déplacé, alors l'historique montre l'ancien et le nouvel horaire, l'auteur et la date.

### F11 — Export iCalendar

**Objectif** : envoyer un événement à un externe ou l'ajouter à un autre agenda. **Priorité** : Devrait — MVP.
**Déroulement** : bouton « Télécharger (.ics) » sur la fiche ; export d'une période depuis la vue liste. Format RFC 5545, fuseau P11, UID stable = identifiant de l'événement, `STATUS:CANCELLED` pour un annulé. Un événement privé exporté par un tiers devient « Occupé ».
**Paramètre** : P12 (export autorisé). **Critères d'acceptation** : étant donné un événement confirmé, alors le fichier contient `DTSTART`/`DTEND` avec le fuseau P11 et l'UID de l'événement ; étant donné P12 = non, alors le bouton n'existe pas et l'API refuse.

## 2.4 Règles de gestion

| Code | Règle | Formule ou condition | Paramètre | Fonctionnalités |
|------|-------|----------------------|-----------|-----------------|
| RG01 | Calendrier personnel unique et automatique | un seul calendrier `personal` actif par (utilisateur, entité), créé à la première lecture | — | F01 |
| RG02 | Calendrier d'entité unique | un seul calendrier `entity` par entité | — | F01 |
| RG03 | Désactivation sans événement à venir | aucun événement non annulé avec fin > maintenant | — | F01 |
| RG04 | Droit d'écrire dans un calendrier | personnel : son propriétaire ; unité : membres de l'unité avec `add_event` ; entité : `manage_calendar` ou `add_event` portée entité | — | F02 |
| RG05 | Cohérence des dates | fin > début ; journée entière : fin ≥ début (dates) | — | F02, F05 |
| RG06 | Durée maximale | fin − début ≤ P10 jours | P10 | F02, F05 |
| RG07 | Chevauchement | A.début < B.fin et B.début < A.fin, B non annulé, la personne n'a pas refusé B ; avertir ou bloquer selon P08 | P08 | F03 |
| RG08 | Annulé = figé | aucune modification ni réponse après annulation ; motif obligatoire | — | F05, F06 |
| RG09 | Horaire changé = nouvelles réponses | si début ou fin change, réponses accepté / provisoire → invité, N03 | — | F05 |
| RG10 | Après le début | réponses refusées après le début ; après la fin, seuls description et catégorie sont modifiables | — | F04, F05 |
| RG11 | Fuseau | saisie et affichage dans le fuseau P11 ; stockage UTC | P11 | F02, F07, F11 |
| RG12 | Rappel dû | début − délai ≤ maintenant < fin, événement non annulé, rappel non acquitté par la personne | P02 | F08 |
| RG13 | Confidentialité | événement privé : détail réservé à l'organisateur, aux participants et aux porteurs de `calendar.view_private` ; les autres reçoivent « Occupé » | P07 | F03, F07, F09, F11 |
| RG14 | Nombre de participants | participants ≤ P09 | P09 | F04 |
| RG15 | Données des externes | nom et email des participants externes anonymisés P13 jours après la fin | P13 | S29 |

## 2.5 Notifications

Canal in-app dès le MVP (centre de notifications d'Omni). Email et SMS quand le module 5 Notifications est installé.

| Code | Événement | Destinataires | Canaux | Modèle | Désactivable par | Délai |
|------|-----------|---------------|--------|--------|------------------|-------|
| N01 | Invitation (création, ajout) | Participant interne invité | In-app ; email (module 5) | `calendar_invitation` | Chaque utilisateur | Immédiat |
| N02 | Réponse à une invitation | Organisateur | In-app | `calendar_answer` | Organisateur | Immédiat |
| N03 | Horaire modifié | Participants non « refusé » | In-app ; email (module 5) | `calendar_rescheduled` | Administrateur du module | Immédiat |
| N04 | Participant retiré | Participant retiré | In-app | `calendar_removed` | Administrateur | Immédiat |
| N05 | Événement annulé | Participants et organisateur s'il n'est pas l'auteur | In-app ; email (module 5) | `calendar_cancelled` | Administrateur | Immédiat |
| N06 | Rappel | Personne qui a posé le rappel | Bandeau in-app ; email, SMS (module 5) | `calendar_reminder` | Chaque utilisateur | À début − délai |

## 2.6 Rapports et indicateurs

| Code | Rapport / indicateur | Mesure | Filtres | Regroupements | Export | Droits |
|------|----------------------|--------|---------|---------------|--------|--------|
| R01 | Activité des calendriers | Nombre d'événements, heures planifiées, annulations (nombre et taux) | Entité, calendrier, catégorie, période | Calendrier, catégorie, mois | CSV | `calendar.report` |
| R02 | Réponses aux invitations | Taux de réponse, taux d'acceptation, délai moyen de réponse | Entité, unité, période | Unité, organisateur | CSV | `calendar.report` |

Définitions : heures planifiées = somme des durées des événements non annulés (journée entière = P05 − P04) ; taux d'annulation = annulés / créés sur la période ; taux de réponse = invitations répondues / invitations envoyées. Calcul à la demande (pas de cache).

## 2.7 Droits par défaut

| Action | Agent | Secrétariat | Responsable d'unité | Direction | Administrateur du module |
|--------|-------|-------------|---------------------|-----------|--------------------------|
| Voir son agenda et les calendriers partagés (`view_event`) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Créer un événement (`add_event`) | ✓ (personnel, son unité) | ✓ (entité) | ✓ (son unité) | ✓ | ✓ |
| Modifier les événements des autres (`change_event`) | — | ✓ (entité) | ✓ (son unité) | — | ✓ |
| Annuler les événements des autres (`cancel_event`) | — | ✓ (entité) | ✓ (son unité) | — | ✓ |
| Voir le détail des événements privés (`view_private`) | — | — | — | — | — (attribution explicite seulement) |
| Gérer les calendriers d'unité et d'entité (`manage_calendar`) | — | ✓ | ✓ (son unité) | — | ✓ |
| Rapports (`report`) | — | — | ✓ (son unité) | ✓ | ✓ |
| Paramètres du module (`admin`) | — | — | — | — | ✓ |

Périmètre par défaut : l'organisateur agit toujours sur ses propres événements, sans droit supplémentaire. `view_private` n'est donné à personne par défaut : c'est une interdiction de fait, levée explicitement (assistante de direction, par exemple). Pas de séparation des tâches requise.
