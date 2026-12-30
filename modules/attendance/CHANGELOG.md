# Changelog

## Non publié — 30/12/2026

- Les quarts publiés du module Planning d'équipes remplacent l'horaire du jour : retards, heures supplémentaires et repos suivent le quart, y compris de nuit.
- La pause prévue n'est plus comptée comme travail quand elle n'est pas pointée (une arrivée, un départ).
- Feuille de présence `/attendance/sheet` : le responsable enregistre les arrivées et départs de son unité.

## 0.1.0 — 21/12/2026

- Première version : horaires, fériés, pointage, calcul des journées et anomalies, types d'absence, acquisition, soldes et corrections (SoD3), demandes à deux niveaux, annulation et réduction, justificatifs, délégation, absences collectives, heures supplémentaires et banque d'heures, feuilles de temps, clôture et régularisations, rapports R01–R10, réactions aux évènements RH.
- Interface `/attendance`.
- Export CSV et iCalendar, import CSV des pointages et des soldes de départ avec simulation.
- Écrans : justificatifs, délégation, absences collectives, création d'horaires (fixes, cycliques, flexibles) et de types d'absence, import.
- Migration : `0001_initial`.
