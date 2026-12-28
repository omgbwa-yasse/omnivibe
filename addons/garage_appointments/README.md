# Add-on `garage_appointments`

Parent : **garage**. Statut : facultatif.

prise de rendez-vous atelier en ligne depuis le portail : créneaux libres, véhicule du client, rappel la veille.

- Écran : `/apps/garage_appointments` (écran générique du kit sectoriel).
- API : `/api/v1/garage_appointments/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `garage_appointments.view`, `garage_appointments.manage`, `garage_appointments.operate`.
- Tests : `addons/garage_appointments/tests`.
