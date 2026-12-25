# 24 Marketing — Référentiel métier

## Normes

| Norme | Élément | Couverture |
|-------|---------|------------|
| RGPD art. 6 et 7 ; loi n° 2024/017 (Cameroun) | Consentement préalable à la prospection | `Subscription.consent_at`, `Lead.consent`, P03 |
| RGPD art. 21 | Droit d'opposition | Désinscription en un clic, liste d'exclusion |
| RFC 2369 / RFC 8058 | `List-Unsubscribe`, désinscription en un clic | En-tête ajouté à chaque email, POST accepté |
| UTM | `utm_campaign` | `Campaign.code`, repris par les pistes du CRM |
| Longueur des SMS (GSM 03.38) | 160 caractères par segment | P08 (320 par défaut, soit deux segments) |

## Logiciels de référence

| Fonctionnalité | monday marketing | Mailchimp |   Marketing | Décision |
|----------------|------------------|-----------|----------------|----------|
| Calendrier de contenu multicanal | Oui | Non | Social | Retenue (`/marketing/calendar`) |
| Validation des contenus | Oui (tableaux) | Non | Non | Retenue, à quatre yeux (RG09, RG17) |
| Emailing, segments | Intégrations | Oui | Oui | Retenue |
| SMS / WhatsApp | Intégrations | SMS | SMS | Retenue (add-on) |
| Test A/B | Non | Oui | Oui | Retenue (RG08) |
| Suivi des ouvertures et des clics | Intégrations | Oui | Oui | Retenue (RG14) |
| Piste créée au clic | Non | Non | Oui | Retenue (P07) |
| ROI par les ventes gagnées | Tableaux | E-commerce | Oui | Retenue, par le code de suivi (RG15) |
| Agents IA de rédaction | Oui | Oui | Oui | Délégué à 140 Passerelle IA |

## Glossaire

| Terme | Nom technique |
|-------|---------------|
| Liste de diffusion | `MailingList` |
| Abonné | `Subscription` |
| Segment | `Segment` |
| Liste d'exclusion | `Suppression` |
| Modèle de message | `MessageTemplate` |
| Campagne | `Campaign` |
| Destinataire | `CampaignRecipient` |
| Lien suivi | `TrackedLink` |
| Coût | `CampaignCost` |
| Publication du calendrier | `ContentItem` |

## Sous-domaines

| SD | Sous-domaine | Objets |
|----|--------------|--------|
| SD01 | Audiences et consentement | MailingList, Subscription, Segment, Suppression |
| SD02 | Messages | MessageTemplate |
| SD03 | Campagnes et suivi | Campaign, CampaignRecipient, TrackedLink, CampaignCost |
| SD04 | Calendrier de contenu | ContentItem |

## Test de profondeur

Couverture des dimensions :
- **Référentiels** : listes, segments, modèles.
- **Entrée** : abonnement, import, interface `subscribe`.
- **Vie** : validation, programmation.
- **Mouvements** : envoi et suivi.
- **Sortie** : désinscription, exclusion, archivage.
- **Conformité** : consentement, fréquence, en-tête `List-Unsubscribe`.
- **Publication** : pages publiques de désinscription.
- **Pilotage** : tableau de bord et statistiques par campagne.
- **Exploitation** : valeurs par défaut, tâche d'envoi.

Les dimensions physiques (D06) et le versionnage (D07) sont sans objet.

Le module compte 10 classes : le domaine est volontairement étroit, car les personnes viennent des modules 9 et 142, le chiffre du module 142 et l'IA du module 140.
