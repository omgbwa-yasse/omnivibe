# Pointeuses

Les pointeuses à badge, empreinte ou visage alimentent les pointages du module 33.

- ZKTeco (protocole ADMS / iclock) : la pointeuse se déclare par son numéro de série. Le serveur web doit renvoyer `/iclock/` vers `/api/v1/attendance_biometric/iclock/` (nginx : `location /iclock/ { proxy_pass http://omni/api/v1/attendance_biometric/iclock/; }`).
- Hikvision (ISAPI, « HTTP listening ») : la pointeuse envoie ses événements à `/api/v1/attendance_biometric/hikvision/<jeton>`.
- Fichier exporté (attlog.dat, TXT, CSV : badge, date heure, état) importable depuis l'écran.
- Le badge se relie au salarié, sinon il doit être son matricule. Chaque passage devient un pointage « Pointeuse » avec les règles du module ; un badge inconnu ou refusé reste au journal.
- Écrit d'après les protocoles publiés, pas essayé sur un appareil réel.
