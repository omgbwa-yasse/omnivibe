# Add-on — Accueil des rendez-vous (`hospital_appointments`)

Parent : **Hôpital** (requiert Rendez-vous). Statut : facultatif.

- **Ce qu'il fait** : les rendez-vous du jour (agenda, créneaux et rappels SMS du module Rendez-vous) deviennent la liste d'accueil ; à l'arrivée, « Patient arrivé » ouvre la consultation sur le dossier du patient (praticien et motif repris) ; la clôture de la consultation termine le rendez-vous.
- **Réglages** : P01 `services` (services médicaux ; vide : tous).
- **API** : `GET hospital_appointments/day`, `POST appointments/<id>/check_in`.
- **Écrans** : `/hospital/reception`.
- **Tests** : `addons/hospital_appointments/tests`.
