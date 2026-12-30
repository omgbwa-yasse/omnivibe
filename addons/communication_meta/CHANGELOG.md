# Changelog — communication_meta

## Non publié — 2026-12-30
- Point d'extension `CHANGE_HANDLERS` : les événements du webhook qui ne sont pas des messages (commentaires) sont transmis aux add-ons.

## 0.1.0 — 2026-12-24
- Comptes WhatsApp Business et pages Facebook (avec Instagram) par entité ; secrets chiffrés ; test de connexion.
- Webhook Meta : vérification de l'abonnement, contrôle de la signature `X-Hub-Signature-256`, messages texte, images, documents, vocaux, vidéos, positions, boutons ; Messenger et Instagram ; échos ignorés ; rejeux sans doublon.
- Envoi par l'API Graph ; règle des 24 heures (WhatsApp : modèle obligatoire au-delà ; Messenger et Instagram : étiquette HUMAN_AGENT jusqu'à 7 jours).
- Modèles WhatsApp synchronisés, envoyés avec leurs variables.
- Accusés : envoyé, remis, lu, échec avec le motif de Meta ; jamais de retour en arrière.
- Pièces reçues copiées dans Omni ou gardées en lien (P03).
- Fournisseur de démonstration et simulateur signé ; écran des comptes ; 8 tests ; catalogue français.
