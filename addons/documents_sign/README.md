# Signature électronique (add-on `documents_sign` du moteur de documents)

Faire signer un PDF en ligne par 1 à 10 personnes, sans compte Omni.

## Parcours
1. **Documents → Signatures électroniques** (`/documents/signatures`) : déposer un PDF (20 Mo au plus), lui donner un titre et un message, puis ajouter les signataires (nom, et courriel ou téléphone).
2. Chaque signataire reçoit un lien personnel (`/signer/<jeton>`), par courriel, ou par SMS avec l'add-on `notifications_sms_whatsapp`. Il lit le PDF, écrit son nom, trace sa signature, coche « J'ai lu le document et je le signe », puis saisit le code reçu (P02, 10 minutes, 5 essais). Il peut aussi refuser en donnant un motif : la demande s'arrête alors.
3. Quand tous ont signé, Omni produit :
   - le **certificat de signature** (PDF) : document, empreinte, heures, signataires, adresses IP, preuves ;
   - le **dossier de preuve** (ZIP) : PDF d'origine intact, certificat, tracés PNG et `journal.json`.
   L'expéditeur est prévenu par courriel.

## Valeur de preuve
- Le PDF est figé à l'envoi, et son empreinte SHA-256 est enregistrée.
- Chaque signature produit une empreinte de ses éléments (document, signataire, nom écrit, heure, IP, navigateur, tracé), chaînée à la signature précédente.
- Chaque étape est inscrite au journal d'audit d'Omni.
- C'est une signature électronique « simple » au sens des textes (eIDAS, loi camerounaise de 2010 sur le commerce électronique). Une signature qualifiée demande un prestataire de certification et un horodatage RFC 3161 : ce sera un connecteur de la vague 5.

## Pour les autres modules
`services.create(actor=…, entity_id=…, title=…, pdf=…, filename=…, signers=[…], source_type=…, source_id=…)`, ou `services.create_from_template(code=…, context=…)` pour un modèle du moteur de documents.

## Droits et réglages
- Droits : `documents_sign.view_signaturerequest`, `add_signaturerequest`, `cancel_signaturerequest` (annuler, relancer).
- P01 : délai pour signer, 15 jours par défaut.
- P02 : code obligatoire.
- La tâche `signatures_expire` tourne toutes les heures.
