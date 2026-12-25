# 01 — Cadrage : 107 Maison de retraite (`nursing_home`)

**Objet** : chambres, résidents (GIR, régime, allergies, payeur), plan de soins, traitements et traçabilité des prises, facturation mensuelle des familles.

## Règles
- RG01 Capacité de la chambre respectée
- RG02 Niveau de dépendance GIR de 1 à 6
- RG03 Traitement sur un résident présent, heures valides
- RG04 Une prise est tracée dans la période du traitement ; refus ou oubli motivés
- RG05 Une facture par résident et par mois au payeur, au prorata des jours (arrivée, départ)

## Écrans
Génériques `/apps/nursing_home` : tableau de bord et une liste par type de fiche, création dans une fenêtre.

## Hors périmètre de cette version
Animations, visites des familles, planning du personnel (module 78), aides publiques, déduction des absences.
