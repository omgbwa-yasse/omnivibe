# Espace locataires (liaison Gestion locative → Espace client)

Pour chaque bail actif ou en préavis, le locataire voit :
- ses appels de loyer : état, montant, numéro de quittance ;
- un appel ouvert se paie par paiement mobile. Une fois l'opérateur d'accord, l'appel est soldé par `pay_rent`, ce qui donne la quittance, puis la facture liée est réglée ;
- ses incidents et leur état.

Le formulaire « Signaler un incident » (P01) crée l'incident sur le logement du bail. La facture d'un appel de loyer n'est pas proposée une seconde fois dans « À payer ».

Requiert : `property_rental`, `portal`, `payments`.
