# 124 Facturation Omni Cloud — Étape 2 : spécification fonctionnelle

Statut : **livré** (29/11/2026). Cadrage : `01-cadrage.md` ; référentiel : `01b-referentiel.md`.

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | Activités | MoSCoW |
|------|----------------|-----------|--------|
| F01 | Catalogue : offres, articles (sièges, modules, usage), prix par pays et devise, taxes, remises | A00 (valeurs livrées) | Doit |
| F02 | Compte de facturation | A01 | Doit |
| F03 | Souscription avec essai gratuit | A02 | Doit |
| F04 | Changement d'offre ou de nombre d'utilisateurs, prorata | A03 | Doit |
| F05 | Modules et add-ons payants à la carte | A04 | Doit |
| F06 | Résiliation en fin de période | A05 | Doit |
| F07 | Usage mesuré (jetons IA, stockage) et dépassement | événement `ai.usage_recorded` | Doit |
| F08 | Factures numérotées sans trou, PDF, avoirs | A06, A11 | Doit |
| F09 | Renouvellement de nuit | A07 | Doit |
| F10 | Prestataires de paiement configurables : Stripe, Flutterwave, CinetPay, PayPal, virement | A08 | Doit |
| F11 | Paiement, retour du client, notifications des prestataires | A09, A09b, A10 | Doit |
| F12 | Virement enregistré, remboursement | A12, A11 | Doit |
| F13 | Relances, suspension en lecture seule, résiliation, réactivation | A13 | Doit |
| F14 | Commissions partenaires, facture électronique nationale | — | Add-ons |

## 2.3 Fiches principales

### F11 — Payer une facture
- **Acteur** : administrateur de l'organisation (`cloud_billing.manage`).
- **Déroulement** :
  1. Il choisit un moyen proposé pour son pays et sa devise.
  2. Omni crée le paiement chez le prestataire et le redirige vers sa page (carte, mobile money, PayPal), ou affiche les instructions de virement.
  3. Au retour, Omni interroge le prestataire côté serveur.
  4. La notification signée du prestataire confirme le paiement : la facture passe à « Payée » et l'abonnement est réactivé s'il était suspendu.
- **Règles** : RG04 (jamais validé sur le seul retour du navigateur), RG05 (notification traitée une seule fois), RG07.
- **Exceptions** : refus du prestataire → tentative « échouée » conservée avec son motif (422).
- **Critères d'acceptation** :
  - Étant donné un retour navigateur « paid » sans notification, alors la facture reste « À payer ».
  - Étant donné une notification CinetPay qui prétend un succès, quand la vérification serveur répond « REFUSED », alors le paiement est « échoué ».
  - Étant donné la même notification Stripe reçue deux fois, alors elle n'est appliquée qu'une fois.

### F13 — Relances et suspension
- Relances aux jours configurés après l'échéance (3, 7, 14 par défaut), par courriel et par événement `billing.invoice_overdue` ; abonnement « paiement en retard ».
- À 21 jours : **suspendu**. Avec `OMNI_EDITION=cloud`, l'API refuse toute écriture (lecture, connexion et facturation restent ouvertes).
- À 90 jours : résilié.
- Le paiement de la dernière facture en retard réactive immédiatement.

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Prix par pays et devise ; jamais de conversion à la volée |
| RG02 | Devise d'un compte figée après sa première facture |
| RG03 | Numérotation sans trou (verrou de ligne) ; facture émise jamais modifiée, corrigée par avoir |
| RG04 | Un paiement ne réussit que sur notification vérifiée ou vérification serveur |
| RG05 | Chaque notification n'est traitée qu'une fois (identifiant d'événement unique) |
| RG06 | Montée en gamme facturée au prorata immédiatement ; descente à la période suivante |
| RG07 | Suspension = lecture seule, levée dès le paiement |
| RG08 | Prestataires, avoirs, remboursements, virements : opérateur uniquement |
| RG09 | Aucune donnée de carte ne transite par Omni (pages hébergées par les prestataires) |

## 2.6 Rapports

Comptes et abonnements, factures à payer et niveau de relance (écran Opérateur). MRR, attrition et conversion des essais : version suivante.

## 2.7 Droits

| Action | Administrateur d'organisation (`cloud_billing.manage`) | Opérateur (administrateur de l'installation) |
|--------|---------------------------------------------------------|-----------------------------------------------|
| Compte, souscription, offre, payer, PDF | ✓ (sa propre organisation) | ✓ |
| Prestataires, facturation de nuit, virement, avoir, remboursement | — | ✓ |