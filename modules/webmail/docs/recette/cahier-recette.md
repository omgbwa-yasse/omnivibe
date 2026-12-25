# 138 Messagerie électronique — Cahier de recette

Couvert par `modules/webmail/tests/test_webmail.py` (16 tests, faux serveur IMAP/SMTP, aucun réseau).

| N° | Scénario | Résultat attendu |
|---|---|---|
| R01 | Contrat, données par défaut, isolement | Conformes ; dossiers standards créés |
| R02 | Adresse invalide, port hors limites, SMTP non chiffré, domaine interdit | Refus RG01 |
| R03 | Mot de passe | Chiffré, absent des réponses API, changé par le seul titulaire (RG02) |
| R04 | Délégué sans puis avec droit d'envoi | Lit ; brouillon refusé puis accepté (RG03) |
| R05 | Synchronisation | 2 importés, pièce jointe, lu/non lu, deuxième passage sans import |
| R06 | Même Message-ID ; sans Message-ID | Doublon par Message-ID ; doublon par empreinte (RG04) |
| R07 | Réponses « Re: » et « RE: » | Même conversation, message d'origine « répondu » (RG05) |
| R08 | Règle de tri | Déplacé, étiqueté, lu ; dossier d'un autre compte refusé (RG08) |
| R09 | HTML piégé | Script, cadre, `onclick`, `javascript:` retirés (RG11) |
| R10 | Serveur injoignable puis rétabli | Compte en erreur sans mot de passe dans le message, puis actif (RG10) |
| R11 | Envoi | Envoyé, dossier Envoyés, signature ; destinataires invalides ou trop nombreux refusés (RG06) |
| R12 | SMTP en panne | En attente, reprise, échec à la 2ᵉ tentative, renvoi possible (RG07) |
| R13 | Modifier un message reçu, pièce sur un envoyé | Refus RG09 ; déplacer et suivre possibles |
| R14 | Répondre à tous, transférer | Destinataires, citation, en-têtes, pièces copiées |
| R15 | Étiquettes, marques, pause, purge | Conformes (RG12) |
| R16 | Parcours complet par l'API | 201, BAL-…, synchronisation, envoi, tableau de bord |
