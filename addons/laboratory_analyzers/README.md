# Automates de laboratoire

Les résultats des automates (HL7 v2 ORU^R01, ASTM E1394) arrivent dans les demandes du module 40.

- Le numéro d'échantillon est le numéro de la demande ; les codes de l'automate se relient aux codes du catalogue (« GLU = glu »).
- Trois entrées : HTTP depuis le middleware (`/api/v1/laboratory_analyzers/inbox/<id>`, en-tête `Authorization: Bearer <jeton>`, réponse ACK HL7), MLLP (`python manage.py lab_mllp_listen --analyzer <id> --port 2575`), message collé à l'écran.
- Chaque valeur passe par les règles du module (unité, intervalle, drapeau, rien ne change après validation). Un résultat déjà saisi est gardé, sauf paramètre P02.
- Le technicien passe toujours la demande en « Résultats saisis » ; le biologiste valide comme avant.
- Testé sur des messages écrits d'après les normes, pas sur un automate réel : caler les codes et le cadrage avec le fournisseur du middleware.
