# Bulletins par email (`payroll_payslip_email`)

Une fois la paie clôturée, chaque salarié reçoit son bulletin en PDF protégé par un mot de passe (date de naissance JJMMAAAA ou matricule, P01). Le chiffrement est AES-128 (norme PDF). Chaque envoi est tracé ; un renvoi ne repart que vers les échecs, sauf « Tout renvoyer ». Envoi automatique possible à la clôture (P02).

- Modules requis : Paie, RH
- Écran : `/payroll/email?period=<id>`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)
- Les adresses sont masquées dans l'API (p***@domaine).

Activation : ajouter `payroll_payslip_email` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
