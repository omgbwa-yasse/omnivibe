# 24 Marketing — Spécification fonctionnelle

## 2.1 Arbre

| Code | Fonctionnalité | MoSCoW |
|------|----------------|--------|
| F01 | Listes de diffusion et abonnés (consentement daté) | Doit |
| F02 | Désinscription, rebonds, liste d'exclusion | Doit |
| F03 | Segments dynamiques (contacts ou pistes du CRM) | Doit |
| F04 | Modèles de message par canal | Doit |
| F05 | Rédiger une campagne email, SMS ou WhatsApp | Doit |
| F06 | Faire valider une campagne | Doit |
| F07 | Envoyer ou programmer | Doit |
| F08 | Test A/B et version gagnante | Devrait |
| F09 | Suivre ouvertures, clics, rebonds, désinscriptions | Doit |
| F10 | Créer des pistes à partir des clics | Devrait |
| F11 | Coûts, chiffre gagné, ROI | Doit |
| F12 | Calendrier de contenu tous canaux, avec relecture | Doit |
| F13 | Publication automatique sur les réseaux | Pourrait (add-on `marketing_social_publish`) |

## 2.2 Grille standard (Campaign, ContentItem)

- **S01–S02** : création et modification ; une campagne envoyée ou annulée est verrouillée.
- **S03** : `duplicate` reprend la version gagnante.
- **S04–S05** : archivage ; suppression refusée.
- **S06** : `CA-{YYYY}-{SEQ:4}` (P12).
- **S07** : listes et calendrier mensuel.
- **S10–S12** : actions groupées et statistiques génériques.
- **S14–S15** : fil de discussion et journal d'audit.
- **S17** : notifications.
- **S21** : validation (P01, P02, P11).
- **S22** : cloisonnement par entité.
- **S24** : pages publiques de désinscription.
- **S26** : `marketing_send` toutes les 5 minutes.
- **S27** : API REST.
- **S29** : consentement, opposition, exclusion.
- **S42** : quota de destinataires (P05).

Les autres lignes sont sans objet.

## 2.3 Fiches

### F01 — Listes et abonnés
Un abonné a un email ou un téléphone (RG03). Sa date de consentement est posée à la création. Un même email n'est inscrit qu'une fois par liste. L'interface `subscribe(list_code, …)` réactive un désabonné avec une nouvelle date de consentement.

### F02 — Désinscription et exclusion
- Chaque email porte un lien `marketing/u/<jeton>` et l'en-tête `List-Unsubscribe`. Un seul clic suffit, sans compte ni question.
- Depuis une campagne envoyée à une liste, le destinataire quitte cette liste. Le lien « Ne plus rien recevoir » l'ajoute à la liste d'exclusion. Une campagne sans liste ajoute l'adresse à l'exclusion directement.
- Une adresse rejetée (`mark-bounced`) ou une plainte (`suppress`) part en exclusion.
- Une adresse exclue ne reçoit plus rien (RG04).

### F03 — Segments
Toutes les règles doivent correspondre (RG02).
- **Champs sur les contacts** : type, ville, pays, étiquette, entreprise, nom, a un email, a un téléphone, créé après.
- **Champs sur les pistes** : température, état, origine, campagne, note minimale, équipe, ville, pays, a un email, a un téléphone, créé après.
- **Opérateurs** : `equals`, `contains`, `in`, `is_true`, `is_false`.
- L'action `count` compte les personnes du segment et celles qu'on peut joindre.

### F05 — Rédiger
- Un modèle choisi doit être du canal de la campagne ; il remplit l'objet et le message (RG06).
- Variables disponibles : `{{ name }}`, `{{ first_name }}`, `{{ company }}`, `{{ entity }}`, `{{ unsubscribe_url }}`.
- Un email exige un objet. Un SMS ou un message WhatsApp respecte P08 et exige l'add-on (RG07).
- `preview-audience` donne le nombre de destinataires et un échantillon.

### F06 — Valider
États : Brouillon → À valider → Validée.
- Le refus renvoie la campagne en brouillon, avec un motif.
- Avec P02, le valideur n'est ni l'auteur ni le propriétaire de la campagne (RG09).
- Avec P01, aucun envoi ni aucune programmation sans validation (RG10).

### F07 — Envoyer ou programmer
- `schedule` exige une date future et repasse par `marketing_send`. `send` envoie tout de suite.
- **Calcul de l'audience** (RG11) : segment et/ou liste. On garde une seule fois chaque adresse, uniquement avec consentement (P03 : abonné, ou piste consentante), et on retire les exclus et ceux qui ont déjà reçu P04 messages en 7 jours. Le tout est plafonné à P05.
- **Envoi** : une erreur sur un destinataire est notée sans arrêter la campagne. Les emails reçoivent le suivi des liens (P10) et le pixel d'ouverture (P09) ; le lien de désinscription est ajouté s'il manque (RG13).

### F08 — Test A/B
Une part P% des destinataires reçoit la version B (objet et/ou message). `pick-winner` désigne la version au meilleur taux selon P06 (ouvertures ou clics) ; en cas d'égalité, A gagne. `duplicate` reprend la version gagnante.

### F09 — Suivi
- Le pixel compte une ouverture.
- Le lien suivi compte un clic (qui vaut aussi ouverture), puis redirige vers l'adresse d'origine.
- `stats` donne envoyés, ouverts, cliqués, taux, désinscrits, échecs, pistes, chiffre, coût, ROI, liens et versions A/B.

### F10 — Pistes au clic
Avec P07, le premier clic d'un destinataire qui n'est pas déjà une piste crée une piste du CRM (origine « campagne », code de suivi, consentement). Cette piste est notée et attribuée par le CRM.

### F11 — ROI
Coût = somme des coûts saisis. Chiffre = affaires gagnées du CRM portant le code de suivi de la campagne. ROI = (chiffre − coût) / coût (RG15).

### F12 — Calendrier de contenu
- **Canaux** : Facebook, Instagram, LinkedIn, X, TikTok, YouTube, blog, email, SMS, WhatsApp, presse, imprimé, radio, événement.
- **États** : Idée → Brouillon → En relecture → Validée → Publiée, ou Annulée.
- **Règles** : limite de longueur par canal (X : 280 ; SMS : P08) (RG16). Le relecteur n'est pas l'auteur (RG17). Une validation est exigée avant publication avec P11 (RG18).
- À la publication, on garde le lien ; on peut ensuite saisir la portée et les interactions (`record-results`).
- La vue mensuelle `/marketing/calendar` montre aussi les envois de campagnes.

## 2.4 Règles

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Numéro de campagne sans trou ; code de suivi tiré du nom | P12 |
| RG02 | Règles de segment : champs et opérateurs connus | — |
| RG03 | Abonné : adresse, consentement daté, unique par liste | — |
| RG04 | Adresse exclue ou rejetée : jamais destinataire | — |
| RG05 | Désinscription en un clic, sans compte | — |
| RG06 | Campagne prête : audience, message, objet pour l'email, modèle du bon canal | — |
| RG07 | SMS / WhatsApp : longueur maximale, add-on installé | P08 |
| RG08 | A/B : part de 1 à 99 %, version B rédigée ; gagnant selon le critère | P06 |
| RG09 | Valideur différent de l'auteur | P02 |
| RG10 | Validation avant envoi ou programmation ; date future | P01 |
| RG11 | Audience : dédoublonnée, consentante, non exclue, limite de fréquence, quota | P03, P04, P05 |
| RG12 | Variables remplacées, inconnues vidées | — |
| RG13 | Lien de désinscription et en-tête `List-Unsubscribe` toujours présents | — |
| RG14 | Ouverture et clic comptés une fois pour les taux ; piste au premier clic | P07, P09, P10 |
| RG15 | ROI = (ventes gagnées au code − coûts) / coûts | — |
| RG16 | Longueur du texte selon le canal | P08 |
| RG17 | Relecteur différent de l'auteur, texte ou visuel présent | P02 |
| RG18 | Validation avant publication | P11 |

## 2.5 Notifications

| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | `marketing.campaign.submitted`, `marketing.content.submitted` | Valideurs (droit `approve_*`) |
| N02 | `marketing.campaign.approved` / `rejected` | Auteur |
| N03 | `marketing.lead.generated` | Commercial attribué (par `crm.lead.created`) |

## 2.6 Rapports

| Code | Rapport |
|------|---------|
| R01 | Statistiques de la campagne (`stats`) |
| R02 | Performance par canal et par objectif (/statistics) |
| R03 | ROI sur 90 jours (tableau de bord) |
| R04 | Calendrier de contenu (`marketing/calendar`) |

## 2.7 Droits

| Action | Chargé marketing | Responsable marketing | Gestionnaire de communauté | Administrateur |
|--------|------------------|-----------------------|----------------------------|----------------|
| Rédiger des campagnes, gérer les listes et segments | ✓ | ✓ | — | ✓ |
| Valider (`approve_campaign`) | — | ✓ | — | ✓ |
| Envoyer, programmer (`send_campaign`) | ✓ | ✓ | — | ✓ |
| Calendrier : rédiger | ✓ | ✓ | ✓ | ✓ |
| Calendrier : valider, publier | — | ✓ | ✓ (publier) | ✓ |
