# Prise de rendez-vous en ligne (liaison Rendez-vous → Espace client, Paiement mobile)

Page publique : `/reserver/<entité>/rendez-vous`.
- Le client choisit, dans l'ordre :
  1. le service ;
  2. le prestataire ;
  3. le jour ;
  4. un créneau libre, calculé par `appointments.free_slots` à partir des disponibilités et des rendez-vous existants.
- Le créneau est réservé tout de suite (rendez-vous « réservé »).
- Il est confirmé une fois le paiement reçu, ou tout de suite si le service est gratuit.
- Sans paiement sous 30 minutes, la commande expire et le rendez-vous est annulé (« Non payé en ligne ») : le créneau redevient libre.
