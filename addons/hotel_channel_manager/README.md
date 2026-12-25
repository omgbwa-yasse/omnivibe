# Booking.com et Expedia

Disponibilités et prix envoyés, réservations reçues, par un channel manager.

- Chaque type de chambre est relié à son code chez le channel manager, avec une majoration du prix en ligne.
- Une réservation, une annulation ou un départ marque le type de chambre « à envoyer » ; `channel_sync` (toutes les 5 min) relit les réservations puis envoie.
- Réservation modifiée : l'ancienne est annulée, la nouvelle créée. Plus de chambre : la réservation est gardée « Refusée ».
- Fournisseurs : `demo` et Channex (`OMNI_CHANNEX_API_KEY`, webhook avec `OMNI_CHANNEX_WEBHOOK_SECRET`, à essayer sur le serveur staging).
