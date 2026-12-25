# Add-on « E-mail → courrier arrivé » (138 → 116)

Enregistre un e-mail reçu comme courrier arrivé dans 116 Correspondances : canal « e-mail », objet, date,
Message-ID en « votre référence », texte et liste des pièces jointes en résumé. L'expéditeur devient le
correspondant (contact existant de même adresse, sinon un contact créé). L'e-mail est marqué « suivi ».

- Requiert : 138 Messagerie électronique, 116 Correspondances, 9 Contacts.
- Qui : une personne qui lit la boîte et peut enregistrer du courrier dans 116.
- API : `POST /api/v1/webmail_mail_registry/<e-mail>/register` `{"unit_id": … (facultatif, imputation)}`.
- Paramètre P41 : enregistrement automatique des e-mails reçus dans les boîtes partagées (par leur titulaire).
- Règles : MR1 e-mail reçu, une seule fois · MR2 droits · MR3 référence et résumé · MR4 automatique.
- Tests : `addons/webmail_mail_registry/tests` (3).
