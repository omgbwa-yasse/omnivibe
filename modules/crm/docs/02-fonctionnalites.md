# 142 CRM — Spécification fonctionnelle

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|------|----------------|--------|-------|
| F01 | Enregistrer une piste (saisie, API, interface) | Doit | MVP |
| F02 | Noter la piste | Doit | MVP |
| F03 | Détecter et fusionner les doublons | Doit | MVP |
| F04 | Attribuer la piste (automatique ou manuel) | Doit | MVP |
| F05 | Qualifier, disqualifier, convertir | Doit | MVP |
| F06 | Gérer les pipelines et les étapes | Doit | MVP |
| F07 | Faire avancer une opportunité (kanban) | Doit | MVP |
| F08 | Lignes de produits de l'opportunité | Devrait | MVP |
| F09 | Gagner, perdre, rouvrir | Doit | MVP |
| F10 | Créer le devis (module 17) | Doit | MVP |
| F11 | Rattacher les comptes par domaine | Devrait | MVP |
| F12 | Repérer les affaires bloquées | Devrait | MVP |
| F13 | Planifier et réaliser les activités | Doit | MVP |
| F14 | Suivre les activités en retard | Devrait | MVP |
| F15 | Séquences de relance | Devrait | MVP |
| F16 | Formulaires de capture | Doit | MVP |
| F17 | Objectifs commerciaux | Devrait | MVP |
| F18 | Tableau de bord, entonnoir, prévisions | Doit | MVP |
| F19 | Enrichissement automatique des sociétés | Pourrait | Add-on `crm_enrichment` |
| F20 | Téléphonie | Ne fera pas | — |

## 2.2 Grille standard (objets principaux : Lead, Opportunity, Activity)

| # | Décision |
|---|----------|
| S01 Création | Oui. Piste : sujet, plus email ou téléphone (RG02). Opportunité : nom ; pipeline et étape par défaut. Activité : type, objet et rattachement (RG17). |
| S02 Modification | Oui. Une fiche close (piste convertie ou écartée, affaire gagnée ou perdue) est verrouillée par le kit (T6). |
| S03 Duplication | Non : la fusion couvre le besoin. |
| S04 Archivage | Oui, action générique « archiver » ; les fiches archivées sont masquées des listes. |
| S05 Suppression | Interdite (409) : on archive. |
| S06 Numérotation | Pistes P01 `PI-{YYYY}-{SEQ:5}`, opportunités P02 `OP-{YYYY}-{SEQ:5}`, annuelle, sans trou. |
| S07 Vues de liste | Écrans génériques, kanban par étape sur `/crm/pipeline`. |
| S08 Vues enregistrées | Celles des écrans génériques. |
| S09 Recherche | `?q=` sur tous les champs texte ; recherche globale (122). |
| S10 Actions groupées | Celles des écrans génériques (transitions). |
| S11 Import | Import générique du module 13 (pistes, comptes). |
| S12 Export | Statistiques /statistics (CSV, XLSX). |
| S13 Pièces jointes | Fil de discussion de la fiche. |
| S14 Discussion | Fil de discussion générique (notes). |
| S15 Historique | Journal d'audit champ par champ ; `StageChange` pour les étapes. |
| S16 Activités | F13. |
| S17 Notifications | Matrice 2.5. |
| S18 Impression | Le devis s'imprime depuis le module 17. |
| S19 Étiquettes | Origines et motifs de perte (listes). |
| S20 Champs personnalisés | Omni Studio (81). |
| S21 Validation | Champs requis par étape (RG12). |
| S22 Multi-entité | Cloisonnement par entité (T10). |
| S23 Multi-devise | Devise par piste et par opportunité. |
| S24 Portail externe | Formulaire de capture public uniquement. |
| S25 Rapports | 2.6. |
| S26 Tâches planifiées | `crm_daily`. |
| S27 API et webhooks | REST complète, événements 2.5. |
| S28 MCP | Via 139 Console IA et 140 Passerelle IA. |
| S29 Données personnelles | Consentement sur la piste ; la personne convertie est gérée par le module 9. |
| S30 Hors-ligne | Non. |
| S31 Accessibilité | Kanban utilisable au clavier par la fiche (champ étape) ; zones de dépôt étiquetées. |
| S32 Type configurable | ActivityType, Stage. |
| S33–S36 | Sans objet (pas de profil de métadonnées, pas d'objet physique, pas de panier). |
| S37 Garde-fou | Archiver plutôt que supprimer ; une étape utilisée ne se supprime pas (PROTECT). |
| S38–S40 | Sans objet en v0.1. |
| S41 Indexation | Origine, campagne, température. |
| S42 Quotas | Limite d'envois par IP (P14). |

## 2.3 Fiches détaillées

### F01 — Enregistrer une piste
- **Acteurs** : commercial, chargé marketing, visiteur (formulaire), modules 24 et 73 (interface `create_lead`).
- **Déroulement** : saisie du sujet, du contact, de l'entreprise, de l'email ou du téléphone, de l'origine et du revenu espéré. Le numéro est attribué (P01). La piste est rattachée à un compte par domaine (RG08), notée (RG03), contrôlée contre les doublons (RG05) puis attribuée (RG04).
- **Exceptions** : ni email ni téléphone → refus RG02.
- **Événement** : `crm.lead.created`.
- **Acceptation** : *Étant donné* une équipe de deux commerciaux, *quand* deux pistes arrivent, *alors* chacun en reçoit une (test `test_rg04_round_robin`).

### F02 — Noter la piste
Les règles actives sont additionnées et le total est borné entre 0 et 100. La piste est chaude à partir de P04 et tiède à partir de P05. L'action `rescore` recalcule la note. *Étant donné* une piste avec email, téléphone, entreprise, une fonction de directeur et un budget de 2 M, *alors* sa note dépasse 60 et elle est chaude.

### F03 — Doublons
À l'enregistrement, on cherche une piste ouverte avec le même email (casse ignorée), le même téléphone (9 derniers chiffres) ou le même couple nom et entreprise. Si on en trouve une, le lien `duplicate_of` est posé et une paire « à vérifier » est créée. Sur cette paire :
- `merge-pair` fusionne les deux pistes (RG06) : la piste gardée prend les champs vides de l'autre et ses activités, l'autre est écartée et archivée ;
- `dismiss` déclare que ce n'est pas un doublon.

La conversion est refusée tant qu'un doublon est signalé, sauf avec `ignore_duplicate`.

### F04 — Attribuer
L'équipe est choisie dans cet ordre :
1. l'équipe saisie sur la piste ;
2. l'équipe dont le territoire contient la ville ;
3. l'équipe dont le territoire contient le pays ;
4. l'équipe P06, sinon la première équipe.

Le commercial est ensuite désigné selon le mode de l'équipe :
- tour à tour ;
- tour à tour pondéré (un membre de poids 2 reçoit deux pistes par tour) ;
- manuel.

Un membre arrivé à son plafond de pistes ouvertes est sauté. L'action `reassign` permet de choisir un commercial (`owner_id`) ou de relancer l'attribution automatique. Désactivable par P03.

### F05 — Qualifier, disqualifier, convertir
- **États** : Nouvelle → Contactée → Qualifiée → Convertie. La piste peut aussi être Écartée, avec un motif obligatoire, puis rouverte.
- **Conversion** (RG07) : le compte est retrouvé par nom ou créé. La personne est retrouvée par les doublons du module 9 ou créée, puis reliée au compte. Le domaine est mémorisé. Une opportunité est ouverte à la première étape du pipeline choisi (sinon celui par défaut), avec le revenu espéré, l'origine et la campagne de la piste. Les activités prévues suivent vers l'opportunité. P13 autorise la conversion d'une piste non qualifiée.

### F06 — Pipelines et étapes
Une étape a un ordre, un genre (ouverte, gagnée ou perdue), une probabilité, un délai de blocage et une liste de champs requis pour en sortir. Un seul pipeline est marqué par défaut. Le contrôle C01 exige au moins une étape ouverte, une gagnée et une perdue.

### F07 — Faire avancer une opportunité
L'action `move-stage` (glisser-déposer sur `/crm/pipeline`) change l'étape sous ces conditions :
- l'opportunité est ouverte ;
- l'étape cible est une étape ouverte du même pipeline ;
- pour avancer, les champs requis de l'étape quittée sont remplis (RG12).

La probabilité prend celle de l'étape, le montant pondéré est recalculé, l'affaire n'est plus bloquée et un `StageChange` est enregistré avec le nombre de jours passés dans l'étape quittée. Événement `crm.opportunity.stage_changed`.

### F08 — Lignes de produits
Sous-total = quantité × prix unitaire − remise. Le montant de l'opportunité est la somme des lignes (RG16). On ne modifie plus les lignes d'une affaire close.

### F09 — Gagner, perdre, rouvrir
- **Gagner** : étape gagnée, probabilité 100, date de clôture, devis si P09, objectifs mis à jour.
- **Perdre** : explication obligatoire et motif obligatoire si P08, concurrent facultatif ; étape perdue, probabilité 0, séquences arrêtées.
- **Rouvrir** : retour à la dernière étape ouverte (RG15).

### F10 — Devis
`make-quote` crée un devis brouillon dans le module 17, pour le compte (sinon le contact). Ce devis reprend les lignes de l'opportunité, ou une ligne au montant de l'affaire au taux P15. Un seul devis par opportunité. Événement `crm.opportunity.quoted`.

### F11 — Comptes par domaine
Une piste ou une opportunité dont l'email appartient à un domaine connu (`AccountDomain`, ou l'email d'un compte) est rattachée à ce compte. Les domaines publics (P12) ne sont jamais rattachés. Désactivable par P11.

### F12 — Affaires bloquées
Chaque nuit, une opportunité ouverte restée dans la même étape plus de N jours est marquée bloquée. N est le délai de l'étape, sinon celui du pipeline, sinon P07. Événement `crm.opportunity.stalled` (N03). Le marquage est levé au changement d'étape, à une activité réalisée ou à la clôture.

### F13 — Activités
Une activité a un type, un objet, une échéance (par défaut aujourd'hui + délai du type), une durée et un responsable. Elle est rattachée à une piste, une opportunité ou un contact (RG17). Quand elle est réalisée :
- son résultat est enregistré ;
- la piste passe à « Contactée » ;
- la date de dernière activité est mise à jour ;
- l'affaire n'est plus bloquée ;
- l'étape suivante de la séquence est planifiée.

La « prochaine activité » de l'opportunité est tenue à jour.

### F14 — Activités en retard
Elles sont comptées sur le tableau de bord. Le jour qui suit l'échéance, l'événement `crm.activity.overdue` (N04) est émis.

### F15 — Séquences
`enroll` inscrit une piste ou une opportunité ouverte dans une séquence, avec une seule séquence active à la fois (RG18). Chaque étape crée une activité à l'échéance prévue, avec le texte du modèle personnalisé ({{ name }}, {{ company }}, {{ owner }}). Réaliser l'activité planifie l'étape suivante. Avec `replied` et l'option « arrêter quand le prospect répond », la séquence se termine. `stop` arrête la séquence et annule ses activités prévues.

### F16 — Formulaires de capture
L'endpoint public `POST /api/v1/crm/capture/<clé>` accepte du JSON ou un formulaire, sans compte. Les protections (RG19) refusent l'envoi dans ces cas :
- le champ piège `website_url` est rempli (le robot reçoit quand même un 200) ;
- le site d'origine n'est pas autorisé ;
- la limite P14 d'envois par IP et par heure est atteinte ;
- l'envoi n'a ni email ni téléphone.

Chaque envoi est conservé, avec le motif du refus le cas échéant. La piste créée porte l'origine, l'équipe, la campagne (`utm_campaign`) et le consentement. L'action `embed-code` fournit l'extrait HTML à coller sur le site.

### F17 — Objectifs
Un objectif est fixé par mois, pour un commercial ou une équipe. Le réalisé est la somme des affaires gagnées et clôturées ce mois-là. Il est recalculé à chaque gain ou réouverture et chaque nuit.

### F18 — Pilotage
Voir 2.6.

## 2.4 Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro de piste et d'opportunité sans trou, remis à zéro chaque année | P01, P02 |
| RG02 | Une piste a un email ou un téléphone | — |
| RG03 | Note = somme des règles actives qui correspondent, bornée de 0 à 100 ; chaude ≥ P04, tiède ≥ P05 | P04, P05 |
| RG04 | Attribution : équipe (piste, ville, pays, P06, première) puis commercial (tour à tour, pondéré, manuel), plafond respecté | P03, P06 |
| RG05 | Doublon : même email, même téléphone (9 derniers chiffres) ou même nom et entreprise, parmi les pistes ouvertes ; conversion bloquée sauf confirmation | — |
| RG06 | Fusion de deux pistes ouvertes seulement ; champs vides complétés, activités déplacées, l'autre piste écartée et archivée | — |
| RG07 | Conversion : compte et personne trouvés ou créés dans le module 9, opportunité à la première étape ouverte | P13 |
| RG08 | Compte par domaine email ; domaines publics exclus ; un compte est un contact de type organisation | P11, P12 |
| RG09 | L'étape appartient au pipeline et a une probabilité de 0 à 100 ; gagnée = 100, perdue = 0 | — |
| RG10 | Une affaire ouverte n'est que dans une étape ouverte ; une affaire close ne change plus d'étape | — |
| RG11 | Montant pondéré = montant × probabilité / 100 | — |
| RG12 | Pour avancer, les champs requis de l'étape quittée sont remplis | — |
| RG13 | Perte : explication obligatoire, motif obligatoire si P08 | P08 |
| RG14 | Gain : devis si P09 ; un seul devis par affaire ; un compte ou un contact est requis | P09, P15 |
| RG15 | Réouverture : retour à la dernière étape ouverte | — |
| RG16 | Montant = somme des lignes ; lignes figées sur une affaire close | — |
| RG17 | Une activité est rattachée à une piste, une opportunité ou un contact | — |
| RG18 | Une seule séquence active par piste ou opportunité ouverte ; séquence avec au moins une étape | — |
| RG19 | Formulaire public : piège, sites autorisés, limite par IP, email ou téléphone | P14 |
| RG20 | Affaire bloquée après le délai de l'étape, sinon du pipeline, sinon P07 | P07 |

## 2.5 Notifications

| Code | Événement | Destinataires | Canaux | Fréquence |
|------|-----------|---------------|--------|-----------|
| N01 | `crm.lead.created` | Commercial attribué | In-app, email | Immédiat |
| N02 | `crm.lead.assigned` | Nouveau commercial | In-app | Immédiat |
| N03 | `crm.opportunity.stalled` | Commercial, chef d'équipe | In-app, email | Une fois par blocage |
| N04 | `crm.activity.overdue` | Responsable de l'activité | In-app | Le lendemain de l'échéance |
| N05 | `crm.opportunity.won` / `lost` | Chef d'équipe | In-app | Immédiat |

Les règles de notification sont paramétrées dans le module 5 (Notifications), qui est abonné aux événements.

## 2.6 Rapports et indicateurs

| Code | Rapport | Mesure | Où |
|------|---------|--------|-----|
| R01 | Entonnoir | Affaires ayant atteint chaque étape, passage à l'étape suivante (%) | `/crm/reports`, `GET crm/reports/funnel` |
| R02 | Prévisions | Montant, montant pondéré et gagné, par mois de clôture prévue (affaires en retard dans le mois en cours) | `/crm/reports`, `GET crm/reports/forecast` |
| R03 | Taux de transformation | Gagnées / (gagnées + perdues) clôturées sur 90 jours | Tableau de bord |
| R04 | Motifs de perte | Affaires perdues par motif | /statistics (regroupement `lost_reason`) |
| R05 | Objectifs | Réalisé / objectif du mois | Tableau de bord, liste des objectifs |
| R06 | Activités | En retard, du jour | Tableau de bord |

## 2.7 Droits par défaut

| Action | Commercial | Responsable commercial | Chargé marketing | Administrateur |
|--------|-----------|------------------------|------------------|----------------|
| Voir pistes et opportunités | ✓ | ✓ | ✓ (pistes) | ✓ |
| Créer et modifier pistes, opportunités, activités | ✓ | ✓ | ✓ (pistes) | ✓ |
| Convertir (`convert_lead`) | ✓ | ✓ | — | ✓ |
| Fusionner (`merge_lead`), réattribuer (`assign_lead`) | — | ✓ | — | ✓ |
| Gagner ou perdre (`close_opportunity`) | ✓ | ✓ | — | ✓ |
| Rouvrir (`reopen_opportunity`) | — | ✓ | — | ✓ |
| Devis (`quote_opportunity`) | ✓ | ✓ | — | ✓ |
| Référentiels, équipes, formulaires | — | ✓ | ✓ (formulaires) | ✓ |
