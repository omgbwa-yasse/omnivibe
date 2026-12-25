# Signature qualifiée et horodatage

Horodatage RFC 3161 du dossier de preuve et envoi à un prestataire de signature qualifiée.

- Chaque document signé reçoit `horodatage.tsr` (jeton tel que reçu) et `horodatage.json` dans son dossier de preuve, via `documents_sign.PROOF_EXTRAS`.
- Autorité : `demo` (sans valeur probante) ou `rfc3161` (`OMNI_TSA_URL`, et `OMNI_TSA_USER` / `OMNI_TSA_PASSWORD` si besoin). Testé le 24/12 contre freetsa.org.
- La signature CMS du jeton n'est pas vérifiée dans Omni ; vérification complète : `openssl ts -verify -data journal.json -in horodatage.tsr -CAfile <chaîne>`.
- Signature qualifiée : `demo` ou Yousign (`OMNI_YOUSIGN_API_KEY`, à essayer dans le bac à sable). L'envoi désactive les liens de signature simple.
