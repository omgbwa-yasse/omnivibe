# Add-on `evidential_archiving`

Parent : **archives**. Statut : facultatif.

Scellement des documents archivés (empreinte chaînée, horodatage, journal intègre) selon NF Z42-013.

- Écran : `/apps/evidential_archiving` (écran générique du kit sectoriel).
- API : `/api/v1/evidential_archiving/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `evidential_archiving.view`, `evidential_archiving.manage`, `evidential_archiving.operate`.
- Tests : `addons/evidential_archiving/tests`.
