# 4 Localisation

Module du noyau : comment les dates, heures, nombres et montants s'affichent pour une entité, et pour chaque utilisateur.

## Réglages (Configuration → Localisation)

| Code | Réglage | Défaut | Portée |
|------|---------|--------|--------|
| P01 | Langue de l'interface | fr | organisation, entité, utilisateur (le menu Compte reste prioritaire) |
| P02 | Pays des formats | pays de l'entité | organisation, entité |
| P03 | Calendrier d'affichage | grégorien | organisation, entité, utilisateur |
| P04 | Chiffres | latins | organisation, entité, utilisateur |
| P05 | Format horaire | 24 h | organisation, entité, utilisateur |
| P06 | Premier jour de la semaine | lundi | organisation, entité, utilisateur |
| P07 | Fuseau horaire | serveur | organisation, entité ; repris par l'Agenda si son propre fuseau est vide |
| P08 | Système de mesure | métrique | organisation, entité |

- Calendriers proposés pour P03 : hégirien Umm al-Qura ou civil, persan, éthiopien, hébraïque, bouddhiste, indien, japonais.
- Chiffres proposés pour P04 : arabes orientaux, persans, devanagari, bengalis, thaïs.

Contrôles C01 (fuseau IANA valide) et C02 (pays à 2 lettres), non bloquants.

## Fonctionnement

- Le serveur réduit ces réglages à une étiquette standard BCP 47, par exemple `fr-CM-u-ca-gregory-nu-latn-hc-h23` ou `fr-SA-u-ca-islamic-umalqura-nu-arab-hc-h23`. L'API `GET /api/v1/localization/context?entity=` la renvoie avec le sens d'écriture, le fuseau, le premier jour, la devise et le système de mesure.
- L'interface la reçoit par `getT()`, qui renvoie `intl` et `timeZone`, lus une fois par requête. Toutes les dates, heures, nombres et montants des écrans l'utilisent, via `formatDate`, `formatDateTime`, `formatSize` et `Intl`.
- Les dates restent **enregistrées** en calendrier grégorien et en UTC : le calendrier et le fuseau ne changent que l'affichage.
- **Sens d'écriture** : `<html dir>` suit la langue (droite à gauche pour l'arabe, l'hébreu, le persan, l'ourdou…). Les écrans utilisent déjà les propriétés logiques de Tailwind (`ms-`, `ps-`, `rtl:`).

## Limites

- Langues de l'interface : français et anglais. Ajouter l'arabe demande ses traductions (`fr.json`, catalogues Django) ; le reste est prêt.
- La grille de l'Agenda (jour, semaine, mois) reste construite en calendrier grégorien ; les dates affichées ailleurs suivent P03.
- Pas encore de conversion d'unités : P08 est exposé aux modules (stock, transport) qui en auront besoin.